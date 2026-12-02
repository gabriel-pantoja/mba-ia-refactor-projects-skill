const express = require('express');
const { settings } = require('./config/settings');
const Database = require('./database/connection');
const { initSchema } = require('./database/schema');
const CheckoutService = require('./services/checkoutService');
const ReportService = require('./services/reportService');
const UserService = require('./services/userService');
const makeCheckoutController = require('./controllers/checkoutController');
const makeAdminController = require('./controllers/adminController');
const makeUserController = require('./controllers/userController');
const buildRouter = require('./routes');
const errorHandler = require('./middlewares/errorHandler');
const logger = require('./utils/logger');

/** Composition root: the only place that wires concrete dependencies. */
async function createApp() {
    const db = new Database(settings.dbPath);
    await initSchema(db, { seed: settings.seedData, seedUserPassword: settings.seedUserPassword });

    const router = buildRouter({
        checkoutController: makeCheckoutController(new CheckoutService(db)),
        adminController: makeAdminController(new ReportService(db)),
        userController: makeUserController(new UserService(db)),
    });

    const app = express();
    app.use(express.json());
    app.use('/api', router);
    app.use(errorHandler);
    return { app, db };
}

if (require.main === module) {
    createApp()
        .then(({ app }) => {
            app.listen(settings.port, () => logger.info(`Frankenstein LMS rodando na porta ${settings.port}...`));
        })
        .catch((err) => {
            logger.error(`Falha ao iniciar: ${err.message}`);
            process.exit(1);
        });
}

module.exports = { createApp };
