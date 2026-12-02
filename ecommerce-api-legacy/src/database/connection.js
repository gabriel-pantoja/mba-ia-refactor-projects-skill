const sqlite3 = require('sqlite3');

const promisifyRun = (raw, sql, params) =>
    new Promise((resolve, reject) => {
        raw.run(sql, params, function (err) {
            if (err) return reject(err);
            resolve({ lastID: this.lastID, changes: this.changes });
        });
    });

const promisifyGet = (raw, sql, params) =>
    new Promise((resolve, reject) => raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row))));

const promisifyAll = (raw, sql, params) =>
    new Promise((resolve, reject) => raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows))));

/**
 * Promise wrapper over a single sqlite3 connection.
 * Statements and transactions are serialized through a queue so a transaction
 * never interleaves with statements from other requests.
 */
class Database {
    constructor(path) {
        this.raw = new sqlite3.Database(path);
        this.queue = Promise.resolve();
        this.direct = {
            run: (sql, params = []) => promisifyRun(this.raw, sql, params),
            get: (sql, params = []) => promisifyGet(this.raw, sql, params),
            all: (sql, params = []) => promisifyAll(this.raw, sql, params),
        };
    }

    _exclusive(task) {
        const result = this.queue.then(task);
        this.queue = result.catch(() => {});
        return result;
    }

    run(sql, params) { return this._exclusive(() => this.direct.run(sql, params)); }
    get(sql, params) { return this._exclusive(() => this.direct.get(sql, params)); }
    all(sql, params) { return this._exclusive(() => this.direct.all(sql, params)); }

    /** Runs `work(tx)` atomically; rolls back if it throws. `tx` has run/get/all. */
    transaction(work) {
        return this._exclusive(async () => {
            await this.direct.run('BEGIN');
            try {
                const result = await work(this.direct);
                await this.direct.run('COMMIT');
                return result;
            } catch (err) {
                await this.direct.run('ROLLBACK');
                throw err;
            }
        });
    }

    close() {
        return new Promise((resolve, reject) => this.raw.close((err) => (err ? reject(err) : resolve())));
    }
}

module.exports = Database;
