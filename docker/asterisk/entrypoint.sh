#!/usr/bin/env bash
# Asterisk entrypoint (Faz 23): secret'ları .env'den gelen ortam değişkenleriyle
# template'lere enjekte edip gerçek .conf dosyalarını üretir, sonra Asterisk'i
# önplanda (foreground) çalıştırır. Secret'lar ASLA imaja/git'e düz metin girmez.
#
# envsubst BİR WHITELIST ile çağrılır — böylece Asterisk'in kendi ${EXTEN},
# ${CALLERID(num)} gibi dialplan değişkenleri YANLIŞLIKLA boşaltılmaz; yalnız
# bizim listelediğimiz değişkenler değiştirilir.
set -euo pipefail

TPL=/etc/asterisk/templates

# PJSIP: transport + dahili test endpoint'leri (9001/9002).
envsubst '${EXT_9001_PASSWORD} ${EXT_9002_PASSWORD} ${ASTERISK_EXTERNAL_IP}' \
    < "$TPL/pjsip.conf.template" > /etc/asterisk/pjsip.conf

# SIP trunk yalnız açıkça etkinleştirilmişse eklenir (AÇIK KARAR, ADR-040).
if [ "${SIP_TRUNK_ENABLED:-false}" = "true" ]; then
    echo "[entrypoint] SIP trunk ETKIN — trunk bloğu ekleniyor."
    envsubst '${SIP_TRUNK_HOST} ${SIP_TRUNK_USERNAME} ${SIP_TRUNK_PASSWORD} ${SIP_TRUNK_FROM_NUMBER}' \
        < "$TPL/pjsip_trunk.conf.template" >> /etc/asterisk/pjsip.conf
else
    echo "[entrypoint] SIP trunk KAPALI (SIP_TRUNK_ENABLED!=true) — yalnız dahili endpoint'ler."
fi

# Dialplan: yalnız ${ARI_APP}'i değiştir; ${EXTEN}/${CALLERID} Asterisk'e kalsın.
envsubst '${ARI_APP}' < "$TPL/extensions.conf.template" > /etc/asterisk/extensions.conf

# ARI kullanıcısı/parolası.
envsubst '${ARI_USER} ${ARI_PASSWORD}' < "$TPL/ari.conf.template" > /etc/asterisk/ari.conf

# Üretilen config dosyaları asterisk kullanıcısına ait olmalı, salt-okunur.
chown asterisk:asterisk /etc/asterisk/pjsip.conf /etc/asterisk/extensions.conf /etc/asterisk/ari.conf
chmod 640 /etc/asterisk/pjsip.conf /etc/asterisk/extensions.conf /etc/asterisk/ari.conf

echo "[entrypoint] Config üretildi, Asterisk başlatılıyor..."
# -f: foreground (container PID 1). -U/-G: asterisk kullanıcısı olarak çalış.
exec /usr/sbin/asterisk -f -U asterisk -G asterisk
