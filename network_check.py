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
    <div id="netCheck" style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Inter,sans-serif;
         background:#fff;border-radius:18px;padding:16px 20px;
         box-shadow:0 1px 2px rgba(0,0,0,.04),0 6px 20px rgba(0,0,0,.05);
         display:flex;align-items:center;gap:14px;flex-wrap:wrap">
      <span id="netDot" style="width:34px;height:34px;border-radius:10px;background:#8E8E93;
            display:grid;place-items:center;flex:none;color:#fff;transition:background .3s">
        <span style="display:flex;align-items:flex-end;gap:2px;height:16px">
          <i style="width:3px;height:5px;background:#fff;border-radius:1px"></i>
          <i style="width:3px;height:8px;background:#fff;border-radius:1px"></i>
          <i style="width:3px;height:12px;background:#fff;border-radius:1px"></i>
          <i style="width:3px;height:16px;background:#fff;border-radius:1px"></i>
        </span>
      </span>
      <div style="flex:1;min-width:200px">
        <div style="font-size:.7rem;font-weight:700;letter-spacing:.1em;color:#8E8E93;
             text-transform:uppercase">Your connection right now</div>
        <div id="netMain" style="font-family:Manrope,-apple-system,sans-serif;font-weight:800;color:#1C1C1E;
             font-size:1.08rem;margin-top:2px">Checking...</div>
        <div id="netSub" style="color:#5B5B63;font-size:.86rem;margin-top:2px"></div>
      </div>
    </div>

    <script>
    (function() {
      const dot = document.getElementById("netDot");
      const main = document.getElementById("netMain");
      const sub = document.getElementById("netSub");
      const COLORS = { good: "#16A34A", warning: "#F59E0B", critical: "#DC2626" };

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
