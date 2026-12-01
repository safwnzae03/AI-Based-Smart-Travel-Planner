
import streamlit as st

st.set_page_config(page_title="GPS Location Test")

st.title("📍 Device GPS Location Test")
st.write("Detect your current location using your device.")

params = st.query_params

if "gps_lat" in params and "gps_lon" in params:

    try:
        lat = float(params["gps_lat"])
        lon = float(params["gps_lon"])

        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Invalid coordinates")

        st.success("Your location was detected successfully!")

        st.write("Latitude:", lat)
        st.write("Longitude:", lon)

        st.map([{"lat": lat, "lon": lon}])

        if st.button("Detect Location Again"):
            st.query_params.clear()
            st.rerun()

    except ValueError:
        st.error("Invalid location coordinates.")

else:

    st.html(
        """
        <button id="gpsButton"
            style="padding:12px 20px;
            background:#ff4b4b;
            color:white;
            border:0;
            border-radius:8px;
            cursor:pointer;">
            📍 Get My Current Location
        </button>

        <p id="status"></p>

        <script>
        const button = document.getElementById("gpsButton");
        const status = document.getElementById("status");

        button.addEventListener("click", function() {

            status.innerText = "Requesting location permission...";

            if (!navigator.geolocation) {
                status.innerText =
                    "Geolocation is not supported by your browser.";
                return;
            }

            button.disabled = true;

            navigator.geolocation.getCurrentPosition(

                function(position) {

                    const lat = position.coords.latitude;
                    const lon = position.coords.longitude;

                    status.innerText = "Location detected! Sending coordinates...";

                    const url = new URL(window.location.href);

                    url.searchParams.set("gps_lat", lat);
                    url.searchParams.set("gps_lon", lon);

                    window.location.assign(url.toString());
                },

                function(error) {

                    button.disabled = false;

                    status.innerText =
                        "Location error: " + error.message;
                },

                {
                    enableHighAccuracy: true,
                    timeout: 20000,
                    maximumAge: 0
                }
            );
        });
        </script>
        """,
        unsafe_allow_javascript=True
    )
