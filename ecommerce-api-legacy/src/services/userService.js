const userModel = require('../models/userModel');
const { NotFoundError } = require('../utils/errors');

class UserService {
    constructor(db) {
        this.db = db;
    }

    async deleteUser(id) {
        const removed = await this.db.transaction((tx) => userModel.removeWithDependencies(tx, id));
        if (removed === 0) throw new NotFoundError('Usuário não encontrado');
    }
}

module.exports = UserService;
