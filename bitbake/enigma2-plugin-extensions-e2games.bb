SUMMARY = "E2games - games for Enigma2 receivers"
DESCRIPTION = "A game menu with Pinball (three tables), Solitaire, Bubble Shooter, Sudoku, \
Blocks, 2048, Diamond Mine and LCD Runner. English and Finnish, chosen from the \
system language. HD and FHD skins."
HOMEPAGE = "https://github.com/onni-k/e2games"
SECTION = "extra"
LICENSE = "GPL-3.0-or-later"
LIC_FILES_CHKSUM = "file://LICENSE;md5=1ebbd3e34237af26da5dc08a4e440464"

# Pinned to a release tag commit (v0.6.000); update SRCREV and PV together.
SRC_URI = "git://github.com/onni-k/e2games.git;protocol=https;branch=main;destsuffix=git"
SRCREV = "2f426271e656b1c0f33dfd366b5de3f76313f228"
PV = "0.6.000+git"

# UNPACKDIR exists from Yocto 5.1 on; older releases unpack into WORKDIR
S = "${@d.getVar('UNPACKDIR') or d.getVar('WORKDIR')}/git"

# Pure Python and PNG images: the same package for every receiver
inherit allarch

DEPENDS = "gettext-native"

# Python modules the games use besides those that ship with enigma2's core
RDEPENDS:${PN} = "enigma2 python3-json python3-math"

PLUGINDIR = "${libdir}/enigma2/python/Plugins/Extensions/E2games"

do_compile() {
	for po in ${S}/plugin/po/*.po; do
		lang=$(basename ${po} .po)
		install -d ${B}/locale/${lang}/LC_MESSAGES
		msgfmt -o ${B}/locale/${lang}/LC_MESSAGES/E2games.mo ${po}
	done
}

do_install() {
	install -d ${D}${PLUGINDIR}
	install -m 0644 ${S}/plugin/*.py ${S}/plugin/plugin.png ${D}${PLUGINDIR}/
	cp -R --no-preserve=ownership ${S}/plugin/images ${D}${PLUGINDIR}/
	cp -R --no-preserve=ownership ${B}/locale ${D}${PLUGINDIR}/
	find ${D}${PLUGINDIR} -type d -exec chmod 0755 {} \;
	find ${D}${PLUGINDIR} -type f -exec chmod 0644 {} \;
}

FILES:${PN} = "${PLUGINDIR}"

# remove the Python byte code enigma2 writes next to the plugin at run time
pkg_postrm:${PN}() {
	rm -rf $D${PLUGINDIR}
}
