import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from led_planning.tests import mts04_isolation as guard


class IsolationGuardTests(unittest.TestCase):
    def test_unpinned_process_is_rejected_before_http(self):
        with patch.object(guard,'assert_site',return_value={'site':guard.SITE,'database':guard.DATABASE}), \
             patch.object(guard.subprocess,'check_output',return_value='python frappe serve --port 18042'), \
             patch.object(guard.http.client,'HTTPConnection') as connection:
            with self.assertRaises(RuntimeError): guard.assert_write_site()
            connection.assert_not_called()

    def test_wrong_database_and_redirect_are_rejected(self):
        pinned='python -m frappe.utils.bench_helper frappe --site led-mts.localhost serve --port 18042 --noreload'
        identity={'site':guard.SITE,'database':guard.DATABASE}
        for payload,location in [({'site':guard.SITE,'database':'wrong'},None),(identity,'/login')]:
            response=SimpleNamespace(status=200,read=Mock(return_value=json.dumps({'message':payload}).encode()),
                                     getheader=Mock(return_value=location))
            connection=SimpleNamespace(request=Mock(),getresponse=Mock(return_value=response),close=Mock())
            with patch.object(guard,'assert_site',return_value=identity), \
                 patch.object(guard.subprocess,'check_output',return_value=pinned), \
                 patch.object(guard.http.client,'HTTPConnection',return_value=connection):
                with self.assertRaises(RuntimeError): guard.assert_write_site()
