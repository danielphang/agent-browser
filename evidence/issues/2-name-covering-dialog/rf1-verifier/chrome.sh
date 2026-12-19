SP=$1; PORT=$2
exec "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --remote-debugging-port=$PORT --remote-debugging-address=127.0.0.1 --user-data-dir=$SP/prof --no-first-run --window-size=1200,800 about:blank
