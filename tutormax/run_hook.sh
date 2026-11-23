#!/bin/sh
# Select Python before handing the original stdin to the hook.
policy=$1
shift

unavailable() {
    if [ "$policy" = block ]; then
        echo 'Max 无法运行隐私检查。请确认 Python 3.9+ 可用，再运行 doctor。 / Max could not run the privacy check. Check Python 3.9+ and run doctor.' >&2
        exit 2
    fi
    exit 0
}

run() {
    if [ "$policy" = allow ]; then
        "$@" 2>/dev/null
        exit 0
    fi
    "$@"
    case $? in
        0) exit 0 ;;
        2) exit 2 ;;
    esac
    unavailable
}

cd "${0%/*}/.." || unavailable
probe='import sys; sys.exit(sys.version_info < (3, 9))'
for name in python3 python; do
    if "$name" -c "$probe" </dev/null >/dev/null 2>&1; then
        run "$name" -X utf8 -m tutormax hook "$@"
    fi
done
if py -3 -c "$probe" </dev/null >/dev/null 2>&1; then
    run py -3 -X utf8 -m tutormax hook "$@"
fi
unavailable
