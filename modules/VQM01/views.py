from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from functools import wraps
from . import model
from database import get_user_permissions

bp = Blueprint('VQM01', __name__, template_folder='.')
MODULE_CODE = 'VQM01'
ACCESS_DENIED_MESSAGE = 'Access Denied. You do not have permission to access this module.'

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def get_perms():
    if session.get('is_admin'):
        return {'can_read': 1, 'can_add': 1, 'can_edit': 1, 'can_delete': 1}
    return get_user_permissions(session.get('user_id'), MODULE_CODE)

def _deny_json(include_success=False):
    payload = {'error': ACCESS_DENIED_MESSAGE}
    if include_success:
        payload['success'] = False
    return jsonify(payload), 403

@bp.route('/module/VQM01/')
@login_required
def index():
    permissions = get_perms()
    if not permissions.get('can_read'):
        return render_template('no_access.html'), 403
    return render_template('vqm01.html', permissions=permissions)

@bp.route('/api/module/VQM01/data')
@login_required
def get_data():
    if not get_perms().get('can_read'):
        return _deny_json()
    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 20, type=int)
    return jsonify(model.get_data(page, size))

@bp.route('/api/module/VQM01/all')
@login_required
def get_all():
    return jsonify(model.get_all())

@bp.route('/api/module/VQM01/default')
@login_required
def get_default():
    return jsonify({'default': model.get_default()})

@bp.route('/api/module/VQM01/set-default', methods=['POST'])
@login_required
def set_default():
    perms = get_perms()
    if not perms.get('can_read') or not perms.get('can_edit'):
        return _deny_json(include_success=True)
    data = request.json or {}
    model.set_default(data['id'])
    return jsonify({'success': True})

@bp.route('/api/module/VQM01/save', methods=['POST'])
@login_required
def save():
    perms = get_perms()
    data = request.json or {}
    is_new = not data.get('id')
    if not perms.get('can_read'):
        return _deny_json(include_success=True)
    if is_new and not perms.get('can_add'):
        return _deny_json(include_success=True)
    if not is_new and not perms.get('can_edit'):
        return _deny_json(include_success=True)
    result = model.save_data(data)
    return jsonify(result)

@bp.route('/api/module/VQM01/delete', methods=['POST'])
@login_required
def delete():
    perms = get_perms()
    if not perms.get('can_read') or not perms.get('can_delete'):
        return _deny_json(include_success=True)
    data = request.json or {}
    model.delete_data(data['id'])
    return jsonify({'success': True})
