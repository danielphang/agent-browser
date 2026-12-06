#!/bin/sh
# usage: run-r2hunt.sh <abx project> <www> <out prefix>   (r2 verifier #165: the fix wave's own rules, see r2hunt.html)
python3 "$(dirname "$0")/shape_rate.py" "$1" "$2" "$3-shapes.txt" r2hunt.html 10 'link|Red shoe $20|click' 'checkbox|I accept the terms of service and privacy policy|click' 'option|Paris Remove Paris|click'
python3 "$(dirname "$0")/shape_rate.py" "$1" "$2" "$3-mini.txt" r2hunt.html 30 'link|Mini shoe|click'
