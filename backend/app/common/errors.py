from pymysql import MySQLError
from pymysql.err import IntegrityError
from werkzeug.exceptions import RequestEntityTooLarge

from app.common.response import failure


def register_error_handlers(app):
    @app.errorhandler(ValueError)
    def validation_error(error):
        return failure(str(error), 400)

    @app.errorhandler(400)
    def bad_request(error):
        return failure(getattr(error, "description", "Invalid request."), 400)

    @app.errorhandler(401)
    def unauthorized(_error):
        return failure("Authentication is required.", 401)

    @app.errorhandler(403)
    def forbidden(_error):
        return failure("You do not have permission to perform this action.", 403)

    @app.errorhandler(RequestEntityTooLarge)
    def upload_too_large(_error):
        return failure("Uploaded file must be 5 MB or smaller.", 413)

    @app.errorhandler(404)
    def not_found(_error):
        return failure("The requested resource was not found.", 404)

    @app.errorhandler(MySQLError)
    def database_error(_error):
        app.logger.exception("Database request failed")
        return failure("The database request could not be completed.", 500)

    @app.errorhandler(IntegrityError)
    def integrity_error(_error):
        return failure("A record with one of these values already exists or is still in use.", 409)

    @app.errorhandler(Exception)
    def unexpected_error(_error):
        app.logger.exception("Unexpected request failure")
        return failure("An unexpected error occurred.", 500)
