// Persistence only. `conn` is a Database or a transaction handle (run/get/all).
const findByEmail = (conn, email) => conn.get('SELECT id FROM users WHERE email = ?', [email]);

const create = async (conn, { name, email, passwordHash }) => {
    const { lastID } = await conn.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
        [name, email, passwordHash]);
    return lastID;
};

/** Removes the user and dependent rows (payments, enrollments). Returns deleted user count. */
const removeWithDependencies = async (conn, id) => {
    await conn.run(
        'DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)', [id]);
    await conn.run('DELETE FROM enrollments WHERE user_id = ?', [id]);
    const { changes } = await conn.run('DELETE FROM users WHERE id = ?', [id]);
    return changes;
};

module.exports = { findByEmail, create, removeWithDependencies };
