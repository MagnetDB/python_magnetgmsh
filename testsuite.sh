#!/bin/bash
#

# set -euo pipefail
#TODO: make optionnal set -x

DEBUG=""
PYFLAGS=""
TestWD="${TestWD:-/data/geometries}"

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --debug)
            DEBUG="--debug"
            shift
            ;;
        -P)
            PYFLAGS="-P"
            shift
            ;;
        -h|--help)
            echo "Usage: $0 [OPTIONS] [TestWD]"
            echo "Options:"
            echo "  TestWD        Working directory containing test yaml files"
            echo "                (default: /data/geometries, override via TestWD env var or this argument)"
            echo "  --debug       Enable debug mode"
            echo "  -P            Run python with -P (isolate cwd from sys.path; needed if"
            echo "                python -m fails to find python_magnetgeo from the repo root)"
            echo "  -h, --help    Show this help message"
            exit 0
            ;;
        *)
            TestWD="$1"
            shift
            ;;
    esac
done

# Enable verbose mode if debug is set
if [ -n "$DEBUG" ]; then
    set -x
fi

# Check if TestWD directory exists
if [ ! -d "$TestWD" ]; then
    echo "Error: Directory '$TestWD' does not exist"
    exit 1
fi

TestsAxi="test M9_Be M9Bitters M9_HLtest Oxford1 Oxford HTS-dblpancake-test2 HTS-pancake-test2 HTS-tape-test2 MNougat"
#TestsAxi="M9_Be M9Bitters M9_HLtest"

echo_success() {
  echo -en "[\033[32m  OK  \033[39m]"
  echo 
  return 0
}

echo_failure() {
  echo -en "[\033[31mFAILED\033[39m]"
  echo 
  return 1
}

echo "Axi CAD generation"
for test in ${TestsAxi}; do
    echo -en "${test} : "
    if [ ! -f "${TestWD}/${test}.yaml" ]; then
        echo -e "\033[33mSKIPPED\033[39m (file not found)"
        continue
    fi
    python ${PYFLAGS} -m python_magnetgmsh.cli "${test}.yaml" --wd "${TestWD}" --thickslit > "${test}_gmsh.log" 2>&1
    status=$?
    if [ "$status" != "0" ]; then
	    echo_failure
      exit 1
    else
	    echo_success
    fi
done

echo "Axi CAD generation with Air"
for test in ${TestsAxi}; do
    echo -en "${test} : "
    if [ ! -f "${TestWD}/${test}.yaml" ]; then
        echo -e "\033[33mSKIPPED\033[39m (file not found)"
        continue
    fi
    python ${PYFLAGS} -m python_magnetgmsh.cli "${test}.yaml" --wd "${TestWD}" --thickslit --air 10 6 > "${test}_withAir_gmsh.log" 2>&1
    status=$?
    if [ "$status" != "0" ]; then
	    echo_failure
      exit 1
    else
	    echo_success
    fi
done

echo "Axi Mesh generation with Gmsh"
for test in ${TestsAxi}; do
    echo -en "${test} : "
    if [ ! -f "${TestWD}/${test}.yaml" ]; then
        echo -e "\033[33mSKIPPED\033[39m (file not found)"
        continue
    fi
    python ${PYFLAGS} -m python_magnetgmsh.cli "${test}.yaml" --wd "${TestWD}" --thickslit --mesh > "${test}_mesh_gmsh.log" 2>&1
    status=$?
    if [ "$status" != "0" ]; then
	    echo_failure
      exit 1
    else
	    echo_success
    fi
done

echo "Axi Mesh generation with Gmsh (with Air)"
for test in ${TestsAxi}; do
    echo -en "${test} : "
    if [ ! -f "${TestWD}/${test}.yaml" ]; then
        echo -e "\033[33mSKIPPED\033[39m (file not found)"
        continue
    fi
    python ${PYFLAGS} -m python_magnetgmsh.cli "${test}.yaml" --wd "${TestWD}" --thickslit --air 10 6 --mesh > "${test}_withAir_mesh_gmsh.log" 2>&1
    status=$?
    if [ "$status" != "0" ]; then
	    echo_failure
    else
	    echo_success
    fi
done
