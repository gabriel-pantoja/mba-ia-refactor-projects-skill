const { settings, PAYMENT_STATUS, APPROVED_CARD_PREFIX } = require('../config/settings');
const logger = require('../utils/logger');

/** Simulated gateway. Never logs the card number or the gateway key. */
function charge(card) {
    logger.info(`Processando pagamento (cartão final ${card.slice(-4)}, gateway ${settings.paymentGatewayKey ? 'configurado' : 'não configurado'})`);
    return card.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
}

module.exports = { charge };
