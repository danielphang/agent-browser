// Verifier pages for #9 (local only). OTHER = the other loopback host name, so a frame there is cross-site (OOPIF).
const OTHER = `${location.protocol}//${location.hostname === "localhost" ? "127.0.0.1" : "localhost"}:${location.port}`;
