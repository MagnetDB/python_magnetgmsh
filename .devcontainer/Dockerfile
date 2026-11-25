# syntax=docker/dockerfile:1
ARG PYTHON_VERSION=3.13
ARG UV_VERSION=0.13.5

FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv

FROM python:${PYTHON_VERSION}-slim-trixie

COPY --from=uv /uv /uvx /usr/local/bin/

# Avoid warnings by switching to noninteractive
ENV DEBIAN_FRONTEND=noninteractive

ENV LANG=C.UTF-8 \
    LC_ALL=C.UTF-8

# This Dockerfile adds a non-root user with sudo access. Use the "remoteUser"
# property in devcontainer.json to use it. On Linux, the container user's GID/UIDs
# will be updated to match your local UID/GID (when using the dockerFile property).
# See https://aka.ms/vscode-remote/containers/non-root-user for details.
ARG USERNAME=feelpp
ARG USER_UID=1001
ARG USER_GID=$USER_UID

# OpenGL support (same setup as the nvidia/opengl glvnd runtime images):
# - libglvnd dispatches GL/GLX/EGL calls to the vendor library available at runtime:
#   the NVIDIA driver injected by the NVIDIA container toolkit (--gpus all, see
#   hostRequirements.gpu in devcontainer.json), or Mesa (Intel/AMD through /dev/dri,
#   llvmpipe software rendering otherwise)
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

# Development tools, OpenGL libraries and runtime libraries needed by libgmsh.so
# bundled in the gmsh wheel (OpenGL/X11 are also used by the gmsh GUI via DISPLAY)
RUN echo "/usr/local/nvidia/lib" >> /etc/ld.so.conf.d/nvidia.conf \
    && echo "/usr/local/nvidia/lib64" >> /etc/ld.so.conf.d/nvidia.conf \
    && apt-get update \
    && apt-get -y install --no-install-recommends \
        ca-certificates git git-lfs openssh-client nano vim-nox less \
        iproute2 procps sudo bash-completion lsb-release mesa-utils \
        libglvnd0 libgl1 libglx0 libegl1 libgles2 libglu1-mesa \
        libglx-mesa0 libegl-mesa0 libgl1-mesa-dri \
        libxau6 libxdmcp6 libxcb1 libx11-6 libxext6 \
        libxfixes3 libxrender1 libxcursor1 libxft2 libxinerama1 libfontconfig1 \
        libgomp1 libstdc++6 zlib1g \
    #\
    # When the NVIDIA driver is injected (--gpus all), use it for GLX: on hybrid laptops
    # (PRIME) the X server runs on the iGPU and would otherwise select Mesa\
    && echo 'if [ -z "${__GLX_VENDOR_LIBRARY_NAME:-}" ] && [ -e /usr/lib/x86_64-linux-gnu/libGLX_nvidia.so.0 ]; then export __GLX_VENDOR_LIBRARY_NAME=nvidia; fi' \
        >> /etc/bash.bashrc \
    #\
    # Create a non-root user with sudo support - see https://aka.ms/vscode-remote/containers/non-root-user.\
    && groupadd --gid $USER_GID $USERNAME \
    && useradd -s /bin/bash --uid $USER_UID --gid $USER_GID -m $USERNAME \
    && echo $USERNAME ALL=\(root\) NOPASSWD:ALL > /etc/sudoers.d/$USERNAME \
    && chmod 0440 /etc/sudoers.d/$USERNAME \
    # add github ssh key
    && mkdir -p /home/$USERNAME/.ssh \
    && ssh-keyscan github.com >> /home/$USERNAME/.ssh/known_hosts \
    && chown -R $USERNAME:$USER_GID /home/$USERNAME/.ssh \
    #\
    # Clean up\
    && apt-get autoremove -y \
    && apt-get clean -y \
    && rm -rf /var/lib/apt/lists/*

# Switch back to dialog for any ad-hoc use of apt-get
ENV DEBIAN_FRONTEND=dialog


# add motd see https://gist.github.com/ashgillman/a6aa7a5afc9e146a65fb
RUN echo '[ ! -z "$TERM" -a -r /etc/motd ] && lsb_release -ds && cat /etc/motd' \
    >> /etc/bash.bashrc \
    ; echo "\
    ===================================================================\n\
    = Python MagnetGmsh devcontainer                                  =\n\
    ===================================================================\n\
    \n\
    * python_magnetgmsh and python_magnetgeo (from the python_magnetgeo\n\
    submodule) are installed in editable mode, with the dev and docs\n\
    extras, in the uv virtual env ~/.venv (active by default).\n\
    \n\
    * To reinstall after changing dependencies:\n\
    uv pip install -e '.[dev,docs]' && uv pip install -e ./python_magnetgeo\n\
    (do not use uv sync: it replaces the submodule with the git source)\n\
    \n\
    * To run the tests:\n\
    pytest\n\
    * To run a module from the repo root:\n\
    python -P -m python_magnetgmsh.cli ...\n"\
    > /etc/motd

# Switch to USERNAME
USER ${USERNAME}
ENV HOME=/home/${USERNAME} \
    VIRTUAL_ENV=/home/${USERNAME}/.venv \
    UV_PROJECT_ENVIRONMENT=/home/${USERNAME}/.venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy
ENV PATH="${VIRTUAL_ENV}/bin:${PATH}"

# Empty virtual env, outside the workspace so it does not clash with a host venv;
# packages are installed by postCreateCommand once the workspace is mounted
RUN uv venv --python /usr/local/bin/python3 ${VIRTUAL_ENV}

# set aliases
RUN echo "alias cp='cp -i'" > $HOME/.bash_aliases && \
    echo "alias egrep='egrep --color=auto'" >> $HOME/.bash_aliases && \
    echo "alias fgrep='fgrep --color=auto'" >> $HOME/.bash_aliases && \
    echo "alias grep='grep --color=auto'" >> $HOME/.bash_aliases && \
    echo "alias ls='ls --color=auto'" >> $HOME/.bash_aliases && \
    echo "alias mv='mv -i'" >> $HOME/.bash_aliases && \
    echo "alias rm='rm -i'" >> $HOME/.bash_aliases

WORKDIR /home/${USERNAME}
CMD ["bash"]
