const express = require('express');
const asyncHandler = require('../middlewares/asyncHandler');
const requireAdmin = require('../middlewares/adminAuth');

/** URL + method -> controller. No logic here. */
function buildRouter({ checkoutController, adminController, userController }) {
    const router = express.Router();

    router.post('/checkout', asyncHandler(checkoutController.checkout));
    router.get('/admin/financial-report', requireAdmin, asyncHandler(adminController.financialReport));
    router.delete('/users/:id', requireAdmin, asyncHandler(userController.remove));

    return router;
}

module.exports = buildRouter;
