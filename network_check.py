"""
Live "how is MY connection right now?" check, done in the browser.

Python on the server can't see the traveller's phone signal, so this
small JavaScript snippet asks the browser instead:

    * navigator.onLine        -> online / offline (all browsers)
    * navigator.connection    -> network type (4g / 3g / 2g) and speed
                                 (Chrome, Edge and Android only)

It updates by itself when the connection changes - turn on airplane mode
during a demo to see it flip to "Offline".
"""


def connection_check_html():
    """HTML + JavaScript for a live connection status line."""

    return """
    <div id="netCheck" style="font-family:Inter,system-ui,sans-serif;background:#fff;
         border:1px solid #E2E8F0;border-radius:12px;padding:14px 18px;
         display:flex;align-items:center;gap:12px;flex-wrap:wrap">
      <span id="netDot" style="width:10px;height:10px;border-radius:50%;background:#94A3B8;
            display:inline-block;flex:none"></span>
      <div style="flex:1;min-width:200px">
        <div style="font-size:.7rem;font-weight:700;letter-spacing:.1em;color:#94A3B8;
             text-transform:uppercase">Your connection right now</div>
        <div id="netMain" style="font-weight:700;color:#0F172A;font-size:1rem;margin-top:2px">Checking...</div>
        <div id="netSub" style="color:#475569;font-size:.85rem;margin-top:2px"></div>
      </div>
    </div>

    <script>
    (function() {
      const dot = document.getElementById("netDot");
      const main = document.getElementById("netMain");
      const sub = document.getElementById("netSub");
      const COLORS = { good: "#0F766E", warning: "#D97706", critical: "#B91C1C" };

      function show(status, title, detail) {
        dot.style.background = COLORS[status];
        main.innerText = title;
        sub.innerText = detail;
      }

      function update() {
        if (!navigator.onLine) {
          show("critical", "Offline",
               "No data connection. Your offline maps, screenshots and cash plan matter now.");
          return;
        }

        const c = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
        if (!c || !c.effectiveType) {
          show("good", "Online",
               "This browser doesn't share speed details - try Chrome on Android for a full reading.");
          return;
        }

        const type = c.effectiveType.toUpperCase();
        const speed = c.downlink ? c.downlink + " Mbps" : "unknown speed";
        const delay = c.rtt ? ", " + c.rtt + " ms delay" : "";

        if (c.effectiveType === "4g") {
          show("good", "Strong (" + type + ")", speed + delay + " - fine for maps, payments and video calls.");
        } else if (c.effectiveType === "3g") {
          show("warning", "Patchy (" + type + ")", speed + delay + " - maps load slowly; download offline areas now.");
        } else {
          show("critical", "Weak (" + type + ")", speed + delay + " - expect UPI and maps to fail. Use cash and offline maps.");
        }
      }

      update();
      window.addEventListener("online", update);
      window.addEventListener("offline", update);
      const c = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
      if (c && c.addEventListener) c.addEventListener("change", update);
    })();
    </script>
    """
