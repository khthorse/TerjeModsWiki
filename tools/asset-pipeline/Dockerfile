FROM ubuntu:24.04
ARG BLENDER_VERSION=4.5.12
ARG DZOB_VERSION=5.1.2
ARG DZOB_SHA256=97a902f62717713f21a2f25e157471f70ca0704377b243ee7805bfbb2b5eef1d
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl git python3 xz-utils libgl1 libegl1 libx11-6 libxi6 libxrender1 libxxf86vm1 libxfixes3 libxkbcommon0 libsm6 libice6 libgomp1 libfontconfig1 libdbus-1-3 libxrandr2 libxcursor1 libxinerama1 libwayland-client0 libwayland-cursor0 libwayland-egl1 libxext6 libglib2.0-0t64 libpulse0 libsndfile1 && rm -rf /var/lib/apt/lists/*
RUN set -eu; cd /tmp; \
    archive="blender-${BLENDER_VERSION}-linux-x64.tar.xz"; \
    url="https://download.blender.org/release/Blender4.5"; \
    curl -fSL --retry 3 "$url/$archive" -o "$archive"; \
    curl -fSL --retry 3 "$url/blender-${BLENDER_VERSION}.sha256" -o checksums; \
    grep -F "$archive" checksums > selected.sha256; sha256sum -c selected.sha256; \
    mkdir -p /opt/blender; tar -xJf "$archive" --strip-components=1 -C /opt/blender; \
    rm "$archive" checksums selected.sha256
COPY install_addon.py /opt/pipeline/install_addon.py
RUN curl -fSL --retry 3 "https://github.com/SXDIST/DayZObjectBuilder/releases/download/v${DZOB_VERSION}/DZObjectBuilder-v${DZOB_VERSION}.zip" -o /tmp/dzob.zip \
    && echo "$DZOB_SHA256  /tmp/dzob.zip" | sha256sum -c - \
    && python3 /opt/pipeline/install_addon.py /tmp/dzob.zip && rm /tmp/dzob.zip
ENV PATH="/opt/blender:$PATH" BLENDER_USER_SCRIPTS=/opt/blender-scripts HOME=/work/home PYTHONUNBUFFERED=1
RUN curl -fSL --retry 3 https://github.com/WoozyMasta/imageset-packer/releases/download/v0.1.3/imageset-packer-linux-amd64 -o /usr/local/bin/imageset-packer && echo "21214f54d8a74b8df0c07e5f61f59c23b00d6897a00c11d384044045c6385fd4  /usr/local/bin/imageset-packer" | sha256sum -c - && chmod 755 /usr/local/bin/imageset-packer
COPY pipeline.py probe.py render_codeine.py vanilla_inventory.py hud_atlas.py render_all.py render_model.py material_alpha.py gpu_support.py vanilla_probe.py vanilla_batch.py /opt/pipeline/
WORKDIR /work
ENTRYPOINT ["python3", "/opt/pipeline/pipeline.py"]
CMD ["doctor"]
