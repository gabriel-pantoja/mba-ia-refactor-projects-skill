const { CARD_LENGTH, EMAIL_PATTERN } = require('../config/settings');
const { ValidationError } = require('../utils/errors');

const isNonEmptyString = (v) => typeof v === 'string' && v.trim() !== '';

function parseCheckoutInput(body = {}) {
    const { usr: name, eml: email, pwd: password, c_id: courseId, card } = body;
    const id = Number(courseId);

    if (!isNonEmptyString(name) || !isNonEmptyString(email) || !courseId || !isNonEmptyString(card)) {
        throw new ValidationError('Bad Request');
    }
    if (!EMAIL_PATTERN.test(email)) throw new ValidationError('Bad Request');
    if (!Number.isInteger(id) || id <= 0) throw new ValidationError('Bad Request');
    if (!/^\d+$/.test(card) || card.length < CARD_LENGTH.min || card.length > CARD_LENGTH.max) {
        throw new ValidationError('Bad Request');
    }
    if (password !== undefined && typeof password !== 'string') throw new ValidationError('Bad Request');

    return { name, email, password, courseId: id, card };
}

const makeCheckoutController = (checkoutService) => ({
    async checkout(req, res) {
        const input = parseCheckoutInput(req.body);
        const { enrollmentId } = await checkoutService.checkout(input);
        res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
    },
});

module.exports = makeCheckoutController;
