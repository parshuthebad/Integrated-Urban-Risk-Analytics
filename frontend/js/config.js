// Keep local development on its local API and connect deployed frontends to the public API.
const localHosts = ["localhost", "127.0.0.1"];
window.API_BASE_URL = localHosts.includes(window.location.hostname)
  ? ""
  : "https://integrated-urban-risk-analytics.onrender.com";
