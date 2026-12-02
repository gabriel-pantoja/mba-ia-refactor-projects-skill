const create = (conn, { enrollmentId, amount, status }) =>
    conn.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)', [enrollmentId, amount, status]);

module.exports = { create };
