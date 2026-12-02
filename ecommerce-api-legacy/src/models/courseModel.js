const findActiveById = (conn, id) => conn.get('SELECT * FROM courses WHERE id = ? AND active = 1', [id]);

module.exports = { findActiveById };
