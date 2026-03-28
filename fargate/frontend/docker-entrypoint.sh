#!/bin/sh
set -e

# BACKEND_URL can be explicitly set, or it will be constructed from
# BACKEND_SERVICE (ECS service name) and NAMESPACE (Cloud Map namespace)
# e.g. BACKEND_SERVICE=backend, NAMESPACE=abacus.local  →  http://backend.abacus.local:5000
if [ -z "$BACKEND_URL" ]; then
  BACKEND_SERVICE="${BACKEND_SERVICE:-backend}"
  NAMESPACE="${NAMESPACE:-abacus.local}"
  BACKEND_URL="http://${BACKEND_SERVICE}.${NAMESPACE}:5000"
fi

cat > /usr/local/apache2/conf/proxy.conf <<EOF
ProxyPreserveHost On
ProxyPass /api/ ${BACKEND_URL}/api/
ProxyPassReverse /api/ ${BACKEND_URL}/api/
EOF

exec httpd-foreground
