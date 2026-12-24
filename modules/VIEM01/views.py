from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from functools import wraps
from . import model
from database import get_user_permissions
import va_utils

bp = Blueprint('VIEM01', __name__, template_folder='.')
MODULE_CODE = 'VIEM01'
ACCESS_DENIED_MESSAGE = 'Access Denied. You do not have permission to access this module.'

def _deny_json(include_success=False):
    payload = {'error': ACCESS_DENIED_MESSAGE}
    if include_success:
        payload['success'] = False
    return jsonify(payload), 403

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

@bp.route('/module/VIEM01/')
@login_required
def view():
    perms = get_perms()
    if not perms.get('can_read'):
        return render_template('no_access.html'), 403
    return render_template('viem01.html', permissions=perms)

@bp.route('/api/module/VIEM01/data')
@login_required
def get_data():
    if not get_perms().get('can_read'):
        return _deny_json()
    page = int(request.args.get('page', 1))
    size = int(request.args.get('size', 20))
    data, total = model.get_data(page, size)
    return jsonify({'data': data, 'last_page': (total + size - 1) // size, 'total': total})

@bp.route('/api/module/VIEM01/all')
@login_required
def get_all():
    return jsonify(model.get_all())

@bp.route('/api/module/VIEM01/save', methods=['POST'])
@login_required
def save():
    perms = get_perms()
    data = request.json
    if not perms.get('can_read'):
        return _deny_json(include_success=True)
    is_new = not data.get('id')
    if is_new and not perms.get('can_add'):
        return _deny_json(include_success=True)
    if not is_new and not perms.get('can_edit'):
        return _deny_json(include_success=True)
    row_id = model.save_data(data)
    return jsonify({'success': True, 'id': row_id})

@bp.route('/api/module/VIEM01/delete', methods=['POST'])
@login_required
def delete():
    perms = get_perms()
    if not perms.get('can_read') or not perms.get('can_delete'):
        return _deny_json(include_success=True)
    model.delete_data(request.json.get('id'))
    return jsonify({'success': True})

PARTY_TYPE = 'ImporterExporter'

@bp.route('/api/module/VIEM01/virtual-accounts/<int:party_id>')
@login_required
def get_va(party_id):
    if not get_perms().get('can_read'):
        return _deny_json()
    return jsonify(va_utils.get_va_list(PARTY_TYPE, party_id))

@bp.route('/api/module/VIEM01/virtual-accounts/save', methods=['POST'])
@login_required
def save_va():
    perms = get_perms()
    data = request.json or {}
    is_new = not data.get('id')
    if not perms.get('can_read'):
        return _deny_json(include_success=True)
    if is_new and not perms.get('can_add'):
        return _deny_json(include_success=True)
    if not is_new and not perms.get('can_edit'):
        return _deny_json(include_success=True)
    data['party_type'] = PARTY_TYPE
    row_id = va_utils.save_va(data, session.get('user_id'))
    return jsonify({'success': True, 'id': row_id})

@bp.route('/api/module/VIEM01/virtual-accounts/delete', methods=['POST'])
@login_required
def delete_va():
    perms = get_perms()
    if not perms.get('can_read') or not perms.get('can_delete'):
        return _deny_json(include_success=True)
    va_utils.delete_va(request.json.get('id'))
    return jsonify({'success': True})
