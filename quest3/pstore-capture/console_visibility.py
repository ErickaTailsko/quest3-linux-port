"""First-observation protocol for local shell tests. No transport or reboot."""
import re

import early_console


# Collect the targeted record before trying to list the directory. The shell
# classifies stderr locally: filenames and diagnostic text are never emitted.
OBSERVE = r'''
export LC_ALL=C
classify() {
    case "$1" in
        *"No such file or directory"*) echo not_found ;;
        *"Permission denied"*) echo denied ;;
        *) echo unknown ;;
    esac
}
if test -L "$file"; then exit 29; fi
if meta=$(stat -c %a "$file" 2>&1); then
    printf 'lookup=present\n'
    if ! test -f "$file"; then
        printf 'open=not_regular_or_changed\nrecord=unconfirmed\n'
    else
        # Preserve stdout separately so only a failed redirection is classified.
        # A failure inside emit is fatal, never treated as a missing record.
        exec 3>&1
        if err=$(emit 2>&1 < "$file" >&3); then
            test -z "$err" || exit 34
            printf 'open=captured\n'
        else
            code=$?
            case "$code" in 26|27|28) exit "$code";; esac
            printf 'open=%s\nrecord=unconfirmed\n' "$(classify "$err")"
        fi
        exec 3>&-
    fi
else
    printf 'lookup=%s\nopen=skipped\nrecord=unconfirmed\n' "$(classify "$meta")"
fi
if names=$(ls -1A /sys/fs/pstore 2>&1); then
    if test -z "$names"; then listing=empty
    elif printf '%s\n' "$names" | grep -Fxq console-ramoops-0; then listing=target
    else listing=other
    fi
else
    listing=$(classify "$names")
fi
printf 'listing=%s\n' "$listing"
'''


def assemble(command):
    """Replace only the previous lookup; retain framing and boot checks."""
    lookup = r'''if test -L "$file"; then exit 29
elif test -f "$file"; then emit < "$file" || exit 30
else printf 'record=unconfirmed\n'
fi'''
    if command.count(lookup) != 1:
        raise ValueError('unexpected console protocol')
    return command.replace(lookup, OBSERVE)


COMMAND = assemble(early_console.COMMAND)


def parse(data):
    if len(data) > early_console.FRAME.LIMIT:
        raise ValueError('oversized frame')
    match = re.fullmatch(
        rb'([^\n]+\n[^\n]+\n)lookup=(present|not_found|denied|unknown)\n'
        rb'(?:(bytes=\d+\n[A-Za-z0-9+/=\n]+\nend\n)open=captured\n|'
        rb'open=(skipped|not_found|denied|unknown|not_regular_or_changed)\nrecord=unconfirmed\n)'
        rb'listing=(empty|target|other|denied|not_found|unknown)\n([^\n]+\nsame_boot=1\n)', data)
    if not match:
        raise ValueError('malformed visibility report')
    head, lookup, content, opened, listing, tail = match.groups()
    if (lookup == b'present') == (opened == b'skipped'):
        raise ValueError('inconsistent lookup and open')
    report, payload = early_console.parse(head + (content or b'record=unconfirmed\n') + tail)
    report.update(lookup=lookup.decode(), opened=(opened or b'captured').decode(),
                  listing=listing.decode(), atomic_snapshot=False)
    return report, payload
