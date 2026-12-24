from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from functools import wraps
from . import model
from database import get_user_permissions

bp = Blueprint('INVDS01', __name__, template_folder='.')
MODULE_CODE = 'INVDS01'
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

@bp.route('/module/INVDS01/')
@login_required
def view():
    perms = get_perms()
    if not perms.get('can_read'):
        return render_template('no_access.html'), 403
    return render_template('invds01.html', permissions=perms)

def _table():
    """Which master this request is for: ?kind=proforma picks the pro-forma
    series, anything else the invoice series."""
    return model.PROFORMA_TABLE if request.args.get('kind') == 'proforma' else model.TABLE


@bp.route('/api/module/INVDS01/data')
@login_required
def get_data():
    if not get_perms().get('can_read'):
        return _deny_json()
    page = int(request.args.get('page', 1))
    size = int(request.args.get('size', 20))
    data, total = model.get_data(page, size, _table())
    return jsonify({'data': data, 'last_page': (total + size - 1) // size, 'total': total})

@bp.route('/api/module/INVDS01/all')
@login_required
def get_all():
    return jsonify(model.get_all(_table()))

@bp.route('/api/module/INVDS01/save', methods=['POST'])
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
    try:
        row_id = model.save_data(data, _table())
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    return jsonify({'success': True, 'id': row_id})

@bp.route('/api/module/INVDS01/delete', methods=['POST'])
@login_required
def delete():
    perms = get_perms()
    if not perms.get('can_read') or not perms.get('can_delete'):
        return _deny_json(include_success=True)
    model.delete_data((request.json or {}).get('id'), _table())
    return jsonify({'success': True})
