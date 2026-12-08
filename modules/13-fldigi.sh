# name: fldigi + flmsg + flamp
# group: Digital
# desc: PSK/RTTY/Olivia and the NBEMS emcomm forms suite
# desktop: fldigi*.desktop flmsg*.desktop flamp*.desktop
# default: ON
m_install() { apt_install fldigi flmsg flamp; }
