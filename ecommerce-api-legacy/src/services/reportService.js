const reportModel = require('../models/reportModel');
const { PAYMENT_STATUS } = require('../config/settings');

class ReportService {
    constructor(db) {
        this.db = db;
    }

    async financialReport() {
        const rows = await reportModel.financialRows(this.db);
        const courses = new Map();

        for (const row of rows) {
            if (!courses.has(row.course_id)) {
                courses.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
            }
            if (row.enrollment_id === null) continue;

            const entry = courses.get(row.course_id);
            if (row.payment_status === PAYMENT_STATUS.PAID) entry.revenue += row.payment_amount;
            entry.students.push({
                student: row.student_name ?? 'Unknown',
                paid: row.payment_amount ?? 0,
            });
        }
        return [...courses.values()];
    }
}

module.exports = ReportService;
