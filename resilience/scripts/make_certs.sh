#!/usr/bin/env bash
# Phase C: the Hospital Internal Certificate Authority and every identity card.
#
#   ca.crt / ca.key            Hospital Internal CA (signs everything below)
#   server.crt / server.key    the broker (CN=localhost, SAN localhost + rabbitmq-resilience)
#   <name>.crt / <name>.key    one client certificate per program; the CN IS the RabbitMQ user name
#   rogue-reception.*          a FORGED "reception" card signed by another CA (security test)
#
# Usage: bash scripts/make_certs.sh      (from the resilience/ folder; overwrites certs/)
set -euo pipefail
export MSYS_NO_PATHCONV=1                # Git Bash: do not rewrite "/CN=..." into a Windows path
cd "$(dirname "$0")/../certs" 2>/dev/null || { mkdir -p "$(dirname "$0")/../certs"; cd "$(dirname "$0")/../certs"; }
DAYS=365
CLIENTS="hospital-admin reception ambulance doctor telemetry-device monitor"

# 1) The CA: a self-signed root, trusted by the broker and by every client.
# Python >= 3.13 verifies strictly (VERIFY_X509_STRICT): a CA without keyUsage is refused,
# and every issued certificate needs key identifiers (validation run C1).
CA_EXT=(-addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" -addext "subjectKeyIdentifier=hash")
openssl req -x509 -newkey rsa:2048 -nodes -days $DAYS -keyout ca.key -out ca.crt \
  -subj "/O=Kapla Hospital/CN=Hospital Internal CA" "${CA_EXT[@]}" 2>/dev/null

sign() {  # sign <name> <CN> <extensions>
  openssl req -newkey rsa:2048 -nodes -keyout "$1.key" -out "$1.csr" -subj "/O=Kapla Hospital/CN=$2" 2>/dev/null
  printf '%b\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\n' "$3" > "$1.ext"
  openssl x509 -req -in "$1.csr" -CA "${CA:-ca}.crt" -CAkey "${CA:-ca}.key" -CAcreateserial \
    -days $DAYS -out "$1.crt" -extfile "$1.ext" 2>/dev/null
  rm -f "$1.csr" "$1.ext"
}

# 2) The broker: server authentication, valid for the names clients connect to.
sign server localhost "basicConstraints=CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:localhost,DNS:rabbitmq-resilience"

# 3) The programs: client authentication. CN = RabbitMQ user (ssl_cert_login_from = common_name).
for name in $CLIENTS; do
  sign "$name" "$name" "basicConstraints=CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\nextendedKeyUsage=clientAuth"
done

# 4) The forger: his own CA, and a card that claims to be "reception".
openssl req -x509 -newkey rsa:2048 -nodes -days $DAYS -keyout rogue-ca.key -out rogue-ca.crt \
  -subj "/O=Attacker/CN=Rogue CA" "${CA_EXT[@]}" 2>/dev/null
CA=rogue-ca sign rogue-reception reception "basicConstraints=CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\nextendedKeyUsage=clientAuth"

chmod 644 ./*.key  # the broker container reads its key as user 'rabbitmq' (lab only!)
for f in server $CLIENTS rogue-reception; do
  printf '%-18s %s | issuer: %s\n' "$f" "$(openssl x509 -in $f.crt -noout -subject | sed 's/subject=//')" \
    "$(openssl x509 -in $f.crt -noout -issuer | sed 's/.*CN *= *//')"
done
