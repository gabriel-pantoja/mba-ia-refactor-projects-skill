const userModel = require('../models/userModel');
const courseModel = require('../models/courseModel');
const enrollmentModel = require('../models/enrollmentModel');
const paymentModel = require('../models/paymentModel');
const auditLogModel = require('../models/auditLogModel');
const { hashPassword } = require('./passwordService');
const paymentGateway = require('./paymentGateway');
const { PAYMENT_STATUS } = require('../config/settings');
const { AppError, ValidationError, NotFoundError } = require('../utils/errors');
const logger = require('../utils/logger');

class CheckoutService {
    constructor(db) {
        this.db = db;
    }

    async checkout({ name, email, password, courseId, card }) {
        const course = await courseModel.findActiveById(this.db, courseId);
        if (!course) throw new NotFoundError('Curso não encontrado');

        const existing = await userModel.findByEmail(this.db, email);
        if (!existing && !password) throw new ValidationError('Bad Request');

        const status = paymentGateway.charge(card);
        if (status === PAYMENT_STATUS.DENIED) throw new AppError(400, 'Pagamento recusado');

        const passwordHash = existing ? null : await hashPassword(password);

        // User creation, enrollment, payment and audit log succeed or fail together.
        const enrollmentId = await this.db.transaction(async (tx) => {
            const userId = existing
                ? existing.id
                : await userModel.create(tx, { name, email, passwordHash });
            const newEnrollmentId = await enrollmentModel.create(tx, { userId, courseId });
            await paymentModel.create(tx, { enrollmentId: newEnrollmentId, amount: course.price, status });
            await auditLogModel.record(tx, `Checkout curso ${courseId} por ${userId}`);
            return newEnrollmentId;
        });

        logger.info(`Checkout concluído: matrícula ${enrollmentId}, curso ${courseId}`);
        return { enrollmentId };
    }
}

module.exports = CheckoutService;
