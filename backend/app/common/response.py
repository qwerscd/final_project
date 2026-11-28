from flask import jsonify


def success(data=None, message=""):
    return jsonify({"success": True, "data": data, "message": message})


def failure(message, status=400):
    return jsonify({"success": False, "data": None, "message": message}), status


def page_result(records, total, page, size):
    return {
        "records": records,
        "total": total,
        "page": page,
        "size": size,
    }
