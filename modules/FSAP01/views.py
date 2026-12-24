from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from functools import wraps
from . import model
from database import get_user_permissions

bp = Blueprint('FSAP01', __name__, template_folder='.')
MODULE_CODE = 'FSAP01'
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


def _deny_json(include_ok=False):
    payload = {'error': ACCESS_DENIED_MESSAGE}
    if include_ok:
        payload['ok'] = False
    return jsonify(payload), 403


@bp.route('/module/FSAP01/')
@login_required
def view():
    perms = get_perms()
    if not perms.get('can_read'):
        return render_template('no_access.html'), 403
    return render_template('fsap01.html', permissions=perms)


@bp.route('/api/module/FSAP01/sap-invoice-logs')
@login_required
def sap_invoice_logs():
    if not get_perms().get('can_read'):
        return _deny_json()
    page = int(request.args.get('page', 1))
    size = int(request.args.get('size', 50))
    data, total = model.get_sap_invoice_logs(page, size)
    return jsonify({'data': data, 'last_page': (total + size - 1) // size, 'total': total})


@bp.route('/api/module/FSAP01/sap-cn-logs')
@login_required
def sap_cn_logs():
    if not get_perms().get('can_read'):
        return _deny_json()
    page = int(request.args.get('page', 1))
    size = int(request.args.get('size', 50))
    data, total = model.get_sap_cn_logs(page, size)
    return jsonify({'data': data, 'last_page': (total + size - 1) // size, 'total': total})


@bp.route('/api/module/FSAP01/gst-logs')
@login_required
def gst_logs():
    if not get_perms().get('can_read'):
        return _deny_json()
    page = int(request.args.get('page', 1))
    size = int(request.args.get('size', 50))
    data, total = model.get_gst_logs(page, size)
    return jsonify({'data': data, 'last_page': (total + size - 1) // size, 'total': total})


# ── SAP Integration console ───────────────────────────────────────────────────

@bp.route('/api/module/FSAP01/callback-logs')
@login_required
def callback_logs():
    if not get_perms().get('can_read'):
        return _deny_json()
    page = int(request.args.get('page', 1))
    size = int(request.args.get('size', 50))
    data, total = model.get_callback_logs(page, size)
    return jsonify({'data': data, 'last_page': (total + size - 1) // size, 'total': total})


@bp.route('/api/module/FSAP01/outbound-logs')
@login_required
def outbound_logs():
    if not get_perms().get('can_read'):
        return _deny_json()
    page = int(request.args.get('page', 1))
    size = int(request.args.get('size', 50))
    data, total = model.get_outbound_logs(page, size, request.args.get('type') or None)
    return jsonify({'data': data, 'last_page': (total + size - 1) // size, 'total': total})


@bp.route('/api/module/FSAP01/sap-queue')
@login_required
def sap_queue_list():
    if not get_perms().get('can_read'):
        return _deny_json()
    page = int(request.args.get('page', 1))
    size = int(request.args.get('size', 50))
    data, total = model.get_sap_queue(page, size, request.args.get('status') or None)
    return jsonify({'data': data, 'last_page': (total + size - 1) // size, 'total': total})


@bp.route('/api/module/FSAP01/sap-queue/manual-send', methods=['POST'])
@login_required
def sap_queue_manual_send():
    """One-shot re-attempt of a queued/failed SAP posting."""
    perms = get_perms()
    if not perms.get('can_read') or not perms.get('can_edit'):
        return _deny_json(include_ok=True)
    queue_id = (request.json or {}).get('queue_id')
    if not queue_id:
        return jsonify({'ok': False, 'error': 'queue_id required'}), 400
    import sap_queue
    return jsonify(sap_queue.manual_send(queue_id))


# ── Staging table endpoints ───────────────────────────────────────────────────

@bp.route('/api/module/FSAP01/staging/push', methods=['POST'])
@login_required
def staging_push():
    """Write invoice data into invoice_sap_staging (processing_status = 'N')."""
    perms = get_perms()
    if not perms.get('can_read') or not perms.get('can_add'):
        return _deny_json(include_ok=True)

    invoice_id = (request.json or {}).get('invoice_id')
    if not invoice_id:
        return jsonify({'ok': False, 'error': 'invoice_id required'}), 400

    from flask import session as _session
    result = model.push_invoice_to_staging(invoice_id, pushed_by=_session.get('username'))
    return jsonify(result)


@bp.route('/api/module/FSAP01/staging/sync', methods=['POST'])
@login_required
def staging_sync():
    """Read SAP response back from staging and update invoice_header."""
    perms = get_perms()
    if not perms.get('can_read') or not perms.get('can_edit'):
        return _deny_json(include_ok=True)
    invoice_id = (request.json or {}).get('invoice_id')
    if not invoice_id:
        return jsonify({'ok': False, 'error': 'invoice_id required'}), 400

    result = model.sync_staging_response(invoice_id)
    return jsonify(result)


@bp.route('/api/module/FSAP01/staging/rows/<int:invoice_id>')
@login_required
def staging_rows(invoice_id):
    """Return all staging rows for a specific invoice (for debug/audit)."""
    if not get_perms().get('can_read'):
        return _deny_json()
    rows = model.get_staging_rows_for_invoice(invoice_id)
    return jsonify({'data': rows, 'total': len(rows)})


@bp.route('/api/module/FSAP01/staging/list')
@login_required
def staging_list():
    """Paginated list of all staging rows with optional status filter."""
    if not get_perms().get('can_read'):
        return _deny_json()
    page   = int(request.args.get('page', 1))
    size   = int(request.args.get('size', 50))
    status = request.args.get('status') or None
    data, total = model.get_staging_rows(page, size, status)
    return jsonify({'data': data, 'last_page': (total + size - 1) // size, 'total': total})


# ── SAP adapter inbound callback ──────────────────────────────────────────────
# Retired: the inbound callback now lives in sap_inbound.py (token-auth,
# registered on /api/sap/callback in app.py), replacing this legacy
# X-SAP-Api-Key + invoice_sap_staging handler.
