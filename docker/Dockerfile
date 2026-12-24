# ERPNext and Frappe v16 as the project was built with, plus the libraries of the forecast.
# The code of this repository is not copied: compose.yaml mounts it, so `git pull` and a restart are enough.
FROM frappe/erpnext:v16.54.0

USER root
RUN apt-get update \
 && apt-get install -y --no-install-recommends libgomp1 \
 && rm -rf /var/lib/apt/lists/* \
 && mkdir -p /data && chown frappe:frappe /data

USER frappe
WORKDIR /home/frappe/led
COPY docker/requirements.txt /tmp/requirements.txt
RUN PY=/home/frappe/frappe-bench/env/bin/python; \
    $PY -m pip install --no-cache-dir -r /tmp/requirements.txt \
    || uv pip install --no-cache --python $PY -r /tmp/requirements.txt

ENTRYPOINT ["/home/frappe/frappe-bench/env/bin/python", "scripts/demo_site.py"]
CMD ["serve"]
