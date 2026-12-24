# ERPNext and Frappe v16 as the project was built with, plus the libraries of the forecast.
# The code of this repository is not copied: compose.yaml mounts it, so `git pull` and a restart are enough.
FROM frappe/erpnext:v16.54.0

USER root
RUN apt-get update \
 && apt-get install -y --no-install-recommends libgomp1 \
 && rm -rf /var/lib/apt/lists/* \
 && mkdir -p /data && chown frappe: /data \
 && printf '#!/bin/sh\ncd /home/frappe/led && exec /home/frappe/frappe-bench/env/bin/python scripts/demo_site.py "$@"\n' > /usr/local/bin/demo \
 && chmod 755 /usr/local/bin/demo

USER frappe
WORKDIR /home/frappe/led
COPY docker/requirements.txt /tmp/requirements.txt
RUN PY=/home/frappe/frappe-bench/env/bin/python; \
    $PY -m pip install --no-cache-dir -r /tmp/requirements.txt \
    || uv pip install --no-cache --python $PY -r /tmp/requirements.txt

# `docker compose exec app demo restore demo` on the command line, `demo serve` at the start.
ENTRYPOINT ["demo"]
CMD ["serve"]
