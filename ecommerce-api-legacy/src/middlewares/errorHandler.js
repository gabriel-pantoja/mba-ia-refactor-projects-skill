const { AppError } = require('../utils/errors');
const logger = require('../utils/logger');

// eslint-disable-next-line no-unused-vars
function errorHandler(err, req, res, next) {
    if (err instanceof AppError) return res.status(err.status).send(err.message);
    if (err.type === 'entity.parse.failed') return res.status(400).send('Bad Request');
    logger.error(`Unhandled error on ${req.method} ${req.path}: ${err.message}`);
    res.status(500).send('Erro interno do servidor');
}

module.exports = errorHandler;
