const create = async (conn, { userId, courseId }) => {
    const { lastID } = await conn.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, courseId]);
    return lastID;
};

module.exports = { create };
