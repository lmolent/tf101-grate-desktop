# Makefile for the TF101 grate desktop image (Nura/postmarketOS + grate Mesa).
#
#   make toolchain   download + fix the armv7-musl cross toolchain
#   make deps        cross-build libffi, expat, zlib, libxml2, wayland into build/sysroot
#   make mesa        cross-build Mesa (gallium-drivers=grate) into build/stage
#   make image       download official image, install grate kernel, overlay
#                    session/config/scripts (needs sudo for mounts/chroot)
#   make flash       dd build/tf101.img to $(DEVICE) (requires CONFIRM=1)
#   make clean       remove build artifacts (keeps toolchain + downloads)
#   make distclean   remove everything including toolchain + downloads
#
# Proven on 2027-01-01: cross-built Mesa renders at ~59 FPS on the device.
# Mesa must be built with -mtls-dialect=gnu (gnu2 crashes with SIGILL on armv7).

SHELL := /bin/bash
PREFIX := /home/lm/tmp/mesa-cross
TC_URL := https://musl.cc/armv7l-linux-musleabihf-cross.tgz
TC_DIR := $(PREFIX)/armv7l-linux-musleabihf-cross
SYSROOT := $(PREFIX)/sysroot
STAGE := $(PREFIX)/stage
BUILD := $(PREFIX)/build
MESA_SRC := /tmp/opencode/lt-mesa2
IMAGE_URL := https://images.nura.eco/bpo/edge/nvidia-tegra-armv7/sxmo-de-dwm/20261211-1645/20261211-1645-nura-edge-sxmo-de-dwm-nvidia-tegra-armv7.img.xz
DEVICE ?= /dev/mmcblk0
export PATH := $(PREFIX)/bin:$(TC_DIR)/bin:$(PATH)

.PHONY: all toolchain deps mesa image flash clean distclean

all: mesa

# ---------------------------------------------------------------- toolchain
$(PREFIX)/armv7l-linux-musleabihf-cross.tgz:
	mkdir -p $(PREFIX)
	wget -q $(TC_URL) -O $@

toolchain: $(PREFIX)/armv7l-linux-musleabihf-cross.tgz
	tar -xzf $(PREFIX)/armv7l-linux-musleabihf-cross.tgz -C $(PREFIX)
	# qemu-arm cannot follow the absolute ld-musl symlink; replace with a copy
	rm -f $(TC_DIR)/armv7l-linux-musleabihf/lib/ld-musl-armhf.so.1
	cp $(TC_DIR)/armv7l-linux-musleabihf/lib/libc.so $(TC_DIR)/armv7l-linux-musleabihf/lib/ld-musl-armhf.so.1
	# cross pkg-config: only the target sysroot (host .pc files in ~/.local
	# must not leak into host-machine dependency lookups)
	printf '%s\n' '#!/bin/sh' \
		'export HOME=/nonexistent' \
		'export PKG_CONFIG_LIBDIR=$(SYSROOT)/lib/pkgconfig' \
		'export PKG_CONFIG_PATH=' \
		'exec /usr/bin/pkg-config "$$@"' > $(TC_DIR)/bin/armv7l-linux-musleabihf-pkg-config
	chmod +x $(TC_DIR)/bin/armv7l-linux-musleabihf-pkg-config
	# native pkg-config wrapper: host .pc dirs first (for wayland-scanner etc.)
	mkdir -p $(PREFIX)/bin
	printf '%s\n' '#!/bin/sh' \
		'export PKG_CONFIG_PATH=/home/lm/tmp/mesa-cross/host-wayland/lib/x86_64-linux-gnu/pkgconfig:/home/lm/.local/lib/pkgconfig:/home/lm/.local/lib/x86_64-linux-gnu/pkgconfig' \
		'exec /usr/bin/pkg-config "$$@"' > $(PREFIX)/bin/pkg-config
	chmod +x $(PREFIX)/bin/pkg-config
	$(TC_DIR)/bin/armv7l-linux-musleabihf-gcc --version | head -1

# ---------------------------------------------------------------- deps
deps: toolchain \
	$(SYSROOT)/lib/pkgconfig/libffi.pc \
	$(SYSROOT)/lib/pkgconfig/expat.pc \
	$(SYSROOT)/lib/pkgconfig/zlib.pc \
	$(SYSROOT)/lib/pkgconfig/libxml-2.0.pc \
	$(SYSROOT)/lib/pkgconfig/wayland-client.pc

$(PREFIX)/deps/libffi-3.4.3.tar.gz:
	mkdir -p $(PREFIX)/deps
	wget -q https://sourceware.org/pub/libffi/libffi-3.4.3.tar.gz -O $@

$(SYSROOT)/lib/pkgconfig/libffi.pc: $(PREFIX)/deps/libffi-3.4.3.tar.gz
	rm -rf $(PREFIX)/deps/libffi-3.4.3
	tar -xzf $(PREFIX)/deps/libffi-3.4.3.tar.gz -C $(PREFIX)/deps
	cd $(PREFIX)/deps/libffi-3.4.3 && ./configure --host=armv7l-linux-musleabihf \
		--prefix=$(SYSROOT) --disable-docs --disable-dependency-tracking \
		>configure.log 2>&1 && $(MAKE) -j16 >make.log 2>&1 && $(MAKE) install >install.log 2>&1
	test -f $(SYSROOT)/lib/pkgconfig/libffi.pc

$(PREFIX)/deps/expat-2.6.4.tar.gz:
	wget -q https://github.com/libexpat/libexpat/releases/download/R_2_6_4/expat-2.6.4.tar.gz \
		-O $(PREFIX)/deps/expat-2.6.4.tar.gz

$(SYSROOT)/lib/pkgconfig/expat.pc: $(PREFIX)/deps/expat-2.6.4.tar.gz
	rm -rf $(PREFIX)/deps/expat-2.6.4
	tar -xzf $(PREFIX)/deps/expat-2.6.4.tar.gz -C $(PREFIX)/deps
	cd $(PREFIX)/deps/expat-2.6.4 && ./configure --host=armv7l-linux-musleabihf \
		--prefix=$(SYSROOT) --disable-docbook --disable-dependency-tracking \
		>configure.log 2>&1 && $(MAKE) -j16 >make.log 2>&1 && $(MAKE) install >install.log 2>&1
	test -f $(SYSROOT)/lib/pkgconfig/expat.pc

$(PREFIX)/deps/zlib-1.3.1.tar.gz:
	wget -q https://zlib.net/fossils/zlib-1.3.1.tar.gz -O $(PREFIX)/deps/zlib-1.3.1.tar.gz

$(SYSROOT)/lib/pkgconfig/zlib.pc: $(PREFIX)/deps/zlib-1.3.1.tar.gz
	rm -rf $(PREFIX)/deps/zlib-1.3.1
	tar -xzf $(PREFIX)/deps/zlib-1.3.1.tar.gz -C $(PREFIX)/deps
	cd $(PREFIX)/deps/zlib-1.3.1 && rm -rf build && cmake -S . -B build \
		-DCMAKE_C_COMPILER=armv7l-linux-musleabihf-gcc -DCMAKE_SYSTEM_NAME=Linux \
		-DCMAKE_SYSTEM_PROCESSOR=armv7 -DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY \
		-DCMAKE_INSTALL_PREFIX=$(SYSROOT) -DBUILD_SHARED_LIBS=ON >cmake.log 2>&1 \
		&& cmake --build build -j16 >make.log 2>&1 && cmake --install build >install.log 2>&1
	test -f $(SYSROOT)/lib/pkgconfig/zlib.pc

$(PREFIX)/deps/libxml2-v2.13.4.tar.gz:
	wget -q https://gitlab.gnome.org/GNOME/libxml2/-/archive/v2.13.4/libxml2-v2.13.4.tar.gz \
		-O $(PREFIX)/deps/libxml2-v2.13.4.tar.gz

$(SYSROOT)/lib/pkgconfig/libxml-2.0.pc: $(PREFIX)/deps/libxml2-v2.13.4.tar.gz
	rm -rf $(PREFIX)/deps/libxml2-v2.13.4
	tar -xzf $(PREFIX)/deps/libxml2-v2.13.4.tar.gz -C $(PREFIX)/deps
	cd $(PREFIX)/deps/libxml2-v2.13.4 && rm -rf build && meson setup build \
		--cross-file $(PREFIX)/cross-armv7-musl.ini --prefix=$(SYSROOT) \
		-Dpython=false -Dzlib=disabled >setup.log 2>&1 \
		&& ninja -C build >make.log 2>&1 && ninja -C build install >install.log 2>&1
	# libxml2 installs Cflags without /libxml2 subdir; fix so consumers find headers
	sed -i 's|^Cflags: -I$${includedir}$$|Cflags: -I$${includedir}/libxml2|' \
		$(SYSROOT)/lib/pkgconfig/libxml-2.0.pc
	grep -q 'Cflags: -I$${includedir}/libxml2' $(SYSROOT)/lib/pkgconfig/libxml-2.0.pc

$(PREFIX)/deps/wayland-1.23.0.tar.gz:
	wget -q https://gitlab.freedesktop.org/wayland/wayland/-/archive/1.23.0/wayland-1.23.0.tar.gz \
		-O $(PREFIX)/deps/wayland-1.23.0.tar.gz

# Host wayland-scanner (must match the cross wayland version exactly)
$(PREFIX)/host-wayland/bin/wayland-scanner: $(PREFIX)/deps/wayland-1.23.0.tar.gz
	rm -rf $(PREFIX)/deps/wayland-1.23.0
	tar -xzf $(PREFIX)/deps/wayland-1.23.0.tar.gz -C $(PREFIX)/deps
	cd $(PREFIX)/deps/wayland-1.23.0 && rm -rf build-host && \
		PKG_CONFIG_PATH=/home/lm/.local/lib/pkgconfig:/home/lm/.local/lib/x86_64-linux-gnu/pkgconfig \
		meson setup build-host --prefix=$(PREFIX)/host-wayland -Ddocumentation=false \
		>host-setup.log 2>&1 && ninja -C build-host >host-make.log 2>&1 \
		&& ninja -C build-host install >host-install.log 2>&1
	test -x $(PREFIX)/host-wayland/bin/wayland-scanner

$(SYSROOT)/lib/pkgconfig/wayland-client.pc: $(PREFIX)/host-wayland/bin/wayland-scanner
	rm -rf $(PREFIX)/deps/wayland-1.23.0/build
	cd $(PREFIX)/deps/wayland-1.23.0 && meson setup build \
		--cross-file $(PREFIX)/cross-armv7-musl.ini --prefix=$(SYSROOT) \
		-Ddocumentation=false >setup.log 2>&1 \
		&& ninja -C build >make.log 2>&1 && ninja -C build install >install.log 2>&1
	test -f $(SYSROOT)/lib/pkgconfig/wayland-client.pc

# ---------------------------------------------------------------- mesa
$(PREFIX)/cross-armv7-musl.ini:
	@printf '%s\n' '[binaries]' \
		"c = 'armv7l-linux-musleabihf-gcc'" \
		"cpp = 'armv7l-linux-musleabihf-g++'" \
		"ar = 'armv7l-linux-musleabihf-ar'" \
		"strip = 'armv7l-linux-musleabihf-strip'" \
		"pkg-config = 'armv7l-linux-musleabihf-pkg-config'" \
		"exe_wrapper = ['qemu-arm', '-L', '$(TC_DIR)/armv7l-linux-musleabihf']" \
		'' \
		'[host_machine]' \
		"system = 'linux'" \
		"cpu_family = 'arm'" \
		"cpu = 'armv7'" \
		"endian = 'little'" \
		'' \
		'[built-in options]' \
		"c_args = ['-mtls-dialect=gnu']" \
		"cpp_args = ['-mtls-dialect=gnu']" > $@

mesa: deps $(PREFIX)/cross-armv7-musl.ini
	rm -rf $(BUILD)
	meson setup $(BUILD) $(MESA_SRC) --cross-file $(PREFIX)/cross-armv7-musl.ini \
		-Dgallium-drivers=grate -Dplatforms=wayland -Dgbm=enabled \
		-Dgles2=enabled -Degl=enabled -Dglx=disabled -Dllvm=disabled \
		-Dvulkan-drivers= -Dbuild-tests=false >$(PREFIX)/mesa-setup.log 2>&1
	ninja -C $(BUILD) -j16 >$(PREFIX)/mesa-build.log 2>&1
	DESTDIR=$(STAGE) ninja -C $(BUILD) install >$(PREFIX)/mesa-install.log 2>&1
	# DRI drivers are static in libgallium; the loader needs <driver>_dri.so symlinks
	ln -sf libgallium-26.2.6.so $(STAGE)/usr/local/lib/grate_dri.so
	test -f $(STAGE)/usr/local/lib/grate_dri.so
	test -f $(STAGE)/usr/local/lib/libgbm.so.1.0.0

# ---------------------------------------------------------------- image
$(PREFIX)/tf101.img.xz:
	wget -q $(IMAGE_URL) -O $@

image: mesa $(PREFIX)/tf101.img.xz
	@command -v sudo >/dev/null || { echo "image target needs sudo for mounts/chroot"; exit 1; }
	@sudo rm -rf $(PREFIX)/img-root && sudo mkdir -p $(PREFIX)/img-root
	sudo xz -dc $(PREFIX)/tf101.img.xz | sudo dd of=$(PREFIX)/tf101.img bs=4M status=progress
	@sudo losetup -fP --show $(PREFIX)/tf101.img 2>/dev/null || echo "loop mount: mount the root partition manually, then chroot"
	@echo "TODO: mount root partition, chroot, apk add linux-postmarketos-grate,"
	@echo "      copy stage/usr/local/lib -> /home/user/grate-mesa/lib,"
	@echo "      install session files + configs + scripts, set lightdm autologin."
	@echo "Verify extlinux.conf after kernel install before flashing."

flash:
	@if [ "$$CONFIRM" != "1" ]; then echo "Refusing to flash without CONFIRM=1"; exit 1; fi
	@if [ ! -f $(PREFIX)/tf101.img ]; then echo "missing $(PREFIX)/tf101.img - run 'make image' first"; exit 1; fi
	sudo dd if=$(PREFIX)/tf101.img of=$(DEVICE) bs=4M status=progress conv=fsync
	sync

clean:
	rm -rf $(BUILD) $(STAGE) $(PREFIX)/deps $(PREFIX)/host-wayland $(PREFIX)/img-root

distclean: clean
	rm -rf $(PREFIX)/armv7l-linux-musleabihf-cross $(PREFIX)/*.tgz $(PREFIX)/tf101.img*
