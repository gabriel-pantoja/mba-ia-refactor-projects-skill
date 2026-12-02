const crypto = require('crypto');
const { settings } = require('../config/settings');
const { AppError } = require('../utils/errors');

const safeEqual = (a, b) => {
    const bufA = Buffer.from(a);
    const bufB = Buffer.from(b);
    return bufA.length === bufB.length && crypto.timingSafeEqual(bufA, bufB);
};

/** Requires `Authorization: Bearer <ADMIN_TOKEN>`. Disabled (503) when no token is configured. */
function requireAdmin(req, res, next) {
    if (!settings.adminToken) return next(new AppError(503, 'Admin access not configured'));
    const token = (req.get('Authorization') || '').replace(/^Bearer\s+/i, '');
    if (!token || !safeEqual(token, settings.adminToken)) return next(new AppError(401, 'Unauthorized'));
    next();
}

module.exports = requireAdmin;
