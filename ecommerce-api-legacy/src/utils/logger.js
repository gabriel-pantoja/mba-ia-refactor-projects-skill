const { settings } = require('../config/settings');

const LEVELS = { error: 0, warn: 1, info: 2, debug: 3 };

const log = (level, message, meta) => {
    if (LEVELS[level] > (LEVELS[settings.logLevel] ?? LEVELS.info)) return;
    const line = `${new Date().toISOString()} [${level.toUpperCase()}] ${message}`;
    const out = level === 'error' || level === 'warn' ? console.error : console.log;
    if (meta === undefined) out(line);
    else out(line, meta);
};

module.exports = {
    error: (msg, meta) => log('error', msg, meta),
    warn: (msg, meta) => log('warn', msg, meta),
    info: (msg, meta) => log('info', msg, meta),
    debug: (msg, meta) => log('debug', msg, meta),
};
