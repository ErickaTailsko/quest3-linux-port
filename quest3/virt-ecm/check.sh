# Appended to the isolated guest init after gadget setup.
peer=
n=0
while [ "$n" -lt 8 ]; do
    for path in /sys/class/net/*; do
        if [ "$(cat "$path/address")" = 02:51:33:00:00:01 ]; then
            [ -z "$peer" ] || fail duplicate-peer
            peer=${path##*/}
        fi
    done
    [ -z "$peer" ] || break
    n=$((n + 1))
    sleep 1
done
[ -n "$peer" ] || fail missing-cdc-peer
[ "$(cat /sys/class/net/usb0/address)" = 02:51:33:00:00:02 ] || fail gadget-mac
driver=$(readlink "/sys/class/net/$peer/device/driver") || fail peer-driver
[ "${driver##*/}" = cdc_ether ] || fail peer-driver
[ "$(cat /sys/class/udc/dummy_udc.0/current_speed)" = high-speed ] || fail link-speed
echo "vm-ecm: peer=$peer driver=cdc_ether speed=high-speed"
dmesg > /tmp/source.log || fail dmesg
grep -q 'Linux version 5.10.246-gd7102a837402-q3-virt-ecm3 ' /tmp/source.log || fail release
grep -q 'cdc_ether' /tmp/source.log || fail cdc-log
/transfer "$peer" || fail transfer
sent=$(sha256sum /tmp/source.log) || fail sender-hash
got=$(sha256sum /tmp/received.log) || fail receiver-hash
[ "${sent%% *}" = "${got%% *}" ] || fail mismatch
tx=$(cat /sys/class/net/usb0/statistics/tx_packets) || fail tx
rx=$(cat /sys/class/net/usb0/statistics/rx_packets) || fail rx
[ "$tx" -gt 2 ] && [ "$rx" -gt 2 ] || fail packets
echo "vm-ecm: sha256=${sent%% *} tx=$tx rx=$rx"
echo "vm-ecm: PASS"
while :; do sleep 60; done
