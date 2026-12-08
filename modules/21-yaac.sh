# name: YAAC
# group: APRS
# desc: APRS map, messaging and iGate client (Java)
# default: ON
m_install() {
  apt_install default-jre unzip
  local d="$HCONSOLE_OPT/yaac"
  fetch https://www.ka2ddo.org/ka2ddo/YAAC.zip /tmp/YAAC.zip
  run mkdir -p "$d"
  run unzip -oq /tmp/YAAC.zip -d "$d"
  desktop_entry yaac "YAAC (APRS)" "java -jar $d/YAAC.jar" "" "HamRadio;"
}
