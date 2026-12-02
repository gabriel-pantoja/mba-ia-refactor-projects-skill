const { ValidationError } = require('../utils/errors');

const makeUserController = (userService) => ({
    async remove(req, res) {
        const id = Number(req.params.id);
        if (!Number.isInteger(id) || id <= 0) throw new ValidationError('Bad Request');
        await userService.deleteUser(id);
        res.send('Usuário deletado com suas matrículas e pagamentos.');
    },
});

module.exports = makeUserController;
