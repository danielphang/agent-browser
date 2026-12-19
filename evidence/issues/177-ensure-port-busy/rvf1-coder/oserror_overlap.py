"""Which exception classes, among those loaded by abx.chrome and its stdlib imports (plus ssl), are an OSError and
also one of the types ws_url turns into the port-in-use error? Only those differ between `except OSError: raise` and
`except http.client.RemoteDisconnected: raise`."""
import http.client
import ssl  # noqa: F401  (urllib may raise ssl errors)

from abx import chrome  # noqa: F401  (loads urllib, json, socket, io)


def subclasses(cls):
    for sub in cls.__subclasses__():
        yield sub
        yield from subclasses(sub)


caught = (ValueError, KeyError, TypeError, http.client.HTTPException)
for cls in sorted({c for c in subclasses(OSError) if issubclass(c, caught)}, key=lambda c: f"{c.__module__}.{c.__name__}"):
    print(f"{cls.__module__}.{cls.__qualname__}  mro={[b.__name__ for b in cls.__mro__[1:-2]]}")
