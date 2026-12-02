const toInt = (value, fallback) => {
    const parsed = parseInt(value, 10);
    return Number.isNaN(parsed) ? fallback : parsed;
};

const settings = {
    port: toInt(process.env.PORT, 3000),
    dbPath: process.env.DB_PATH || ':memory:',
    logLevel: process.env.LOG_LEVEL || 'info',
    // Secrets come only from the environment; never hardcoded or returned in responses.
    paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
    adminToken: process.env.ADMIN_TOKEN || '',
    seedData: process.env.SEED_DATA !== '0',
    seedUserPassword: process.env.SEED_USER_PASSWORD || '',
};

const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });

// Cards starting with this digit are approved by the (simulated) gateway.
const APPROVED_CARD_PREFIX = '4';
const CARD_LENGTH = Object.freeze({ min: 4, max: 19 });
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

module.exports = { settings, PAYMENT_STATUS, APPROVED_CARD_PREFIX, CARD_LENGTH, EMAIL_PATTERN };
