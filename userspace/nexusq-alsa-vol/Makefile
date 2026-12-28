# The Nexus Q's volume: the ALSA control plugin `nexusq_vol`
# (libasound_module_ctl_nexusq_vol.so) and the nexusq-volume command, both built
# from the one curve in nexusq_vol_curve.h.
#
#   make            build both
#   make test       host test of the curve and the scale (tests/test_scale.c)
#   make install DESTDIR=... PLUGINDIR=/usr/lib/alsa-lib
#
# The end-to-end test against a real PulseAudio and alsa-lib's simple mixer is
# tests/run-integration.sh (an Alpine container).

CC       ?= cc
CFLAGS   ?= -O2 -g
# What the plugin cannot be built without, in a variable of its own: abuild
# passes CFLAGS on the make command line, which overrides every assignment
# here, `+=` included -- the first packaged build came out non-PIC (TEXTREL,
# refused by abuild's postcheck). Nothing the caller passes reaches these.
# -DPIC: alsa-lib's plugin-symbol macro references the static-link registry
# (snd_dlsym_start) unless it is told this is a shared object. No
# -fvisibility=hidden: the entry point _snd_ctl_nexusq_vol_open is exported by
# name, and the macro does not mark it visible.
NQV_CFLAGS = -Wall -Wextra -Werror -std=gnu11 -fPIC -DPIC
PKGS      = alsa libpulse
PLUGINDIR ?= /usr/lib/alsa-lib
BINDIR    ?= /usr/bin

PLUGIN = libasound_module_ctl_nexusq_vol.so
TOOL   = nexusq-volume
SCALE  = nexusq_vol_scale.h nexusq_vol_curve.h

all: $(PLUGIN) $(TOOL)

$(PLUGIN): ctl_nexusq_vol.c $(SCALE)
	$(CC) $(CFLAGS) $(NQV_CFLAGS) -shared -o $@ ctl_nexusq_vol.c \
		$$(pkg-config --cflags --libs $(PKGS)) -lm $(LDFLAGS)

$(TOOL): nexusq-volume.c nexusq_vol_curve.h
	$(CC) $(CFLAGS) -Wall -Wextra -Werror -std=gnu11 -o $@ nexusq-volume.c \
		$$(pkg-config --cflags --libs libpulse) -lm $(LDFLAGS)

build/test_scale: tests/test_scale.c $(SCALE)
	@mkdir -p build
	$(CC) -O2 -Wall -Wextra -Werror -I. -o $@ tests/test_scale.c \
		$$(pkg-config --cflags --libs libpulse) -lm

test: build/test_scale
	./build/test_scale

install: $(PLUGIN) $(TOOL)
	install -Dm755 $(PLUGIN) $(DESTDIR)$(PLUGINDIR)/$(PLUGIN)
	install -Dm755 $(TOOL) $(DESTDIR)$(BINDIR)/$(TOOL)

clean:
	rm -rf $(PLUGIN) $(TOOL) build

.PHONY: all test install clean
