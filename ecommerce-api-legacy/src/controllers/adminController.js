const makeAdminController = (reportService) => ({
    async financialReport(req, res) {
        res.json(await reportService.financialReport());
    },
});

module.exports = makeAdminController;
