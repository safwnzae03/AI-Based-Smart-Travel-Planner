"""
Device GPS helpers + a standalone GPS test page.

How browser GPS works with Streamlit:
    1. A small JavaScript snippet asks the browser for the location.
    2. It reloads the page with ?<lat_key>=..&<lon_key>=.. added to the URL.
    3. Python reads those query parameters with read_coords().

Run the test page on its own with:   streamlit run gps_test.py
The main app imports gps_request_html() and read_coords() from here.

Note: browsers only allow GPS on https:// or http://localhost.
"""

import json

import streamlit as st


def read_coords(params, lat_key="gps_lat", lon_key="gps_lon"):
    """Return (lat, lon) from the URL query params, or None if missing/invalid."""

    if lat_key not in params or lon_key not in params:
        return None

    try:
        lat = float(params[lat_key])
        lon = float(params[lon_key])
    except (TypeError, ValueError):
        return None

    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None

    return lat, lon


def gps_request_html(lat_key="gps_lat", lon_key="gps_lon",
                     button_label="Get my current location"):
    """HTML + JavaScript for a 'share my location' button."""

    # json.dumps safely turns Python strings into JavaScript strings.
    lat_js = json.dumps(lat_key)
    lon_js = json.dumps(lon_key)

    return f"""
    <div style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Inter,sans-serif">
      <button id="gpsButton"
        style="padding:11px 20px;background:linear-gradient(135deg,#14B8A6,#0F766E);color:#fff;border:0;
               border-radius:12px;cursor:pointer;font-weight:650;font-size:14px;
               box-shadow:0 10px 22px -12px rgba(15,118,110,.9);
               font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Inter,sans-serif;">
        {button_label}
      </button>
      <p id="gpsStatus" style="margin-top:8px;color:#5B5B63;font-size:13px"></p>
    </div>

    <script>
    (function() {{
      const button = document.getElementById("gpsButton");
      const status = document.getElementById("gpsStatus");

      button.addEventListener("click", function() {{

        if (!navigator.geolocation) {{
          status.innerText = "Geolocation is not supported here - use the fallback option.";
          return;
        }}

        button.disabled = true;
        status.innerText = "Requesting location permission...";

        navigator.geolocation.getCurrentPosition(
          function(position) {{
            status.innerText = "Location found! Loading results...";
            const url = new URL(window.location.href);
            url.searchParams.set({lat_js}, position.coords.latitude.toFixed(6));
            url.searchParams.set({lon_js}, position.coords.longitude.toFixed(6));
            window.location.assign(url.toString());
          }},
          function(error) {{
            button.disabled = false;
            status.innerText = "Location error: " + error.message +
              " - use the destination or manual fallback instead.";
          }},
          {{ enableHighAccuracy: true, timeout: 15000, maximumAge: 60000 }}
        );
      }});
    }})();
    </script>
    """


def main():

    st.set_page_config(page_title="GPS Location Test", page_icon="📍")

    st.title("Device GPS location test")
    st.write("Detect your current location using your device.")

    coords = read_coords(st.query_params)

    if coords:
        lat, lon = coords
        st.success("Your location was detected successfully!")
        st.write("Latitude:", lat)
        st.write("Longitude:", lon)
        st.map([{"lat": lat, "lon": lon}])

        if st.button("Detect Location Again"):
            st.query_params.clear()
            st.rerun()

    else:
        if "gps_lat" in st.query_params:
            st.error("The location in the URL was invalid. Please try again.")

        st.html(gps_request_html(), unsafe_allow_javascript=True)

        with st.expander("GPS not working? Enter coordinates manually"):
            lat = st.number_input("Latitude", value=12.9716, format="%.4f")
            lon = st.number_input("Longitude", value=77.5946, format="%.4f")
            if st.button("Use these coordinates"):
                st.query_params["gps_lat"] = str(lat)
                st.query_params["gps_lon"] = str(lon)
                st.rerun()


# Streamlit runs the script with __name__ == "__main__", but importing this
# file from app.py does not - so the page only draws when run directly.
if __name__ == "__main__":
    main()
