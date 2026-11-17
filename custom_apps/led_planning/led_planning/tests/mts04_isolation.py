"""Site-pinned integration helpers; never operate on another site's database."""
import os
import http.client
import json
import subprocess
import frappe

SITE = 'led-mts.localhost'
DATABASE = '_3c04e55ad708b4ab'


def assert_site():
    if frappe.local.site != SITE or frappe.conf.db_name != DATABASE:
        raise RuntimeError('Refusing non-MTS site or changed configured database')
    actual = frappe.db.sql('SELECT DATABASE()')[0][0]
    if actual != DATABASE:
        raise RuntimeError('Refusing unexpected active database')
    return {'site':SITE, 'database':actual}


def assert_write_site():
    """Require site/db and effective pinned HTTP host before fixture writes."""
    identity = assert_site()
    process = subprocess.check_output(['ps','-eo','args'], text=True)
    expected = 'frappe --site led-mts.localhost serve --port 18042 --noreload'
    matches = [line for line in process.splitlines() if 'frappe.utils.bench_helper' in line and expected in line]
    if len(matches) != 1:
        raise RuntimeError('MTS-pinned test server missing or ambiguous')
    connection = http.client.HTTPConnection('127.0.0.1',18042,timeout=8)
    try:
        connection.request('GET','/api/method/led_planning.tests.mts04_isolation.http_identity',
            headers={'Host':'led-mts.localhost:18042','X-Frappe-Site-Name':SITE})
        response = connection.getresponse(); body = response.read()
        if response.status != 200 or response.getheader('Location') or json.loads(body).get('message') != identity:
            raise RuntimeError('HTTP routing does not match the MTS site/database')
    finally:
        connection.close()
    return identity


@frappe.whitelist(allow_guest=True)
def http_identity():
    # Enabled only for an explicitly configured loopback test server.
    if os.environ.get('MTS04_ISOLATION_PROBE') != '1' or frappe.local.request.remote_addr not in ('127.0.0.1','::1'):
        raise frappe.PermissionError('Isolation probe disabled')
    return assert_site()
