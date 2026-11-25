# syntax=docker/dockerfile:1
ARG PYTHON_VERSION=3.13
ARG UV_VERSION=0.13.5

FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv

FROM python:${PYTHON_VERSION}-slim-trixie
LABEL maintainer="Christophe Trophime <christophe.trophime@lncmi.cnrs.fr>" \
      description="python_magnetgmsh: HiFiMagnet CAD and meshes with Gmsh"

ARG MAGNETGMSH_REPO=https://github.com/MagnetDB/python_magnetgmsh.git
ARG MAGNETGMSH_BRANCH=msite_to_assembly

COPY --from=uv /uv /uvx /usr/local/bin/

ENV LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    VIRTUAL_ENV=/opt/magnetgmsh \
    PATH=/opt/magnetgmsh/bin:$PATH

# OpenGL support (same setup as the nvidia/opengl glvnd runtime images):
# - libglvnd dispatches GL/GLX/EGL calls to the vendor library available at runtime:
#   the NVIDIA driver injected by the NVIDIA container toolkit (docker run --gpus all),
#   or Mesa (Intel/AMD through /dev/dri, llvmpipe software rendering otherwise)
#
# Usage with display (gmsh GUI, --show), X11 forwarding:
#   X11="-e DISPLAY -e XAUTHORITY=/tmp/.xauth -v $XAUTHORITY:/tmp/.xauth:ro -v /tmp/.X11-unix:/tmp/.X11-unix"
#   NVIDIA GPU:               docker run --rm -it $X11 --gpus all magnetgmsh ...
#   NVIDIA on hybrid laptop:  docker run --rm -it $X11 --gpus all \
#                               -e __NV_PRIME_RENDER_OFFLOAD=1 -e __GLX_VENDOR_LIBRARY_NAME=nvidia magnetgmsh ...
#   Intel/AMD GPU:            docker run --rm -it $X11 --device /dev/dri magnetgmsh ...
#   no GPU (software):        docker run --rm -it $X11 -e LIBGL_ALWAYS_SOFTWARE=1 magnetgmsh ...
ENV NVIDIA_VISIBLE_DEVICES=all \
    NVIDIA_DRIVER_CAPABILITIES=graphics,utility
COPY <<'EOF' /usr/share/glvnd/egl_vendor.d/10_nvidia.json
{
    "file_format_version" : "1.0.0",
    "ICD" : {
        "library_path" : "libEGL_nvidia.so.0"
    }
}
EOF

# OpenGL libraries, runtime libraries needed by libgmsh.so bundled in the gmsh wheel,
# then python_magnetgmsh (python_magnetgeo comes from its tool.uv.sources).
# git is only needed at build time; the python_magnetgeo submodule uses an
# ssh url, so it is fetched anonymously over https.
RUN export DEBIAN_FRONTEND=noninteractive \
    && echo "/usr/local/nvidia/lib" >> /etc/ld.so.conf.d/nvidia.conf \
    && echo "/usr/local/nvidia/lib64" >> /etc/ld.so.conf.d/nvidia.conf \
    && apt-get update \
    && apt-get -y install --no-install-recommends \
        ca-certificates git \
        libglvnd0 libgl1 libglx0 libegl1 libgles2 libglu1-mesa \
        libglx-mesa0 libegl-mesa0 libgl1-mesa-dri \
        libxau6 libxdmcp6 libxcb1 libx11-6 libxext6 \
        libxfixes3 libxrender1 libxcursor1 libxft2 libxinerama1 libfontconfig1 \
        libgomp1 libstdc++6 zlib1g \
    && export UV_NO_CACHE=1 \
              UV_PYTHON_DOWNLOADS=never \
              UV_COMPILE_BYTECODE=1 \
              UV_LINK_MODE=copy \
              GIT_CONFIG_COUNT=1 \
              GIT_CONFIG_KEY_0=url.https://github.com/.insteadOf \
              GIT_CONFIG_VALUE_0=git@github.com: \
    && uv venv --python /usr/local/bin/python3 /opt/magnetgmsh \
    && uv pip install --python /opt/magnetgmsh/bin/python \
        "python_magnetgmsh @ git+${MAGNETGMSH_REPO}@${MAGNETGMSH_BRANCH}" \
    && apt-get -y purge git \
    && apt-get -y autoremove --purge \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /data
CMD ["python_magnetgmsh", "--help"]
