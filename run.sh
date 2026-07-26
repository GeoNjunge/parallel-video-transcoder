#!/bin/sh

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)

# Ensure we are operating from the project root directory
cd "$SCRIPT_DIR" || exit 1

show_help() {
    echo "Usage: ./run.sh [command] [path]"
    echo ""
    echo "Commands:"
    echo "  convert    Execute production parallel video conversion pipeline"
    echo "  benchmark  Execute single-threaded vs multi-process performance benchmarks"
    echo "  help       Display available options"
}

case "$1" in
    convert)
        echo "Launching Parallel Transcoder Pipeline..."
        python3 -m converter.parallel_convert "${2:-.}"
        ;;
    benchmark)
        echo "Initializing Microbenchmarking Suite..."
        python3 -m utils.benchmark "${2:-.}"
        ;;
    *)
        show_help
        exit 1
        ;;
esac