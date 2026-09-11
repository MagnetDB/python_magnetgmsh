#FROM nvidia/opengl:1.2-glvnd-runtime-ubuntu20.04
#FROM trophime/opengl:1.2-glvnd-runtime-debian11
FROM trophime/opengl:1.3.2-runtime-debian12

USER root

# Avoid warnings by switching to noninteractive
ENV DEBIAN_FRONTEND=noninteractive

# Setup demo environment variables
ENV LANG=en_US.UTF-8 \
    LANGUAGE=en_US.UTF-8 \
    LC_ALL=C.UTF-8 \
    OMPI_MCA_btl_vader_single_copy_mechanism=none

# This Dockerfile adds a non-root user with sudo access. Use the "remoteUser"
# property in devcontainer.json to use it. On Linux, the container user's GID/UIDs
# will be updated to match your local UID/GID (when using the dockerFile property).
# See https://aka.ms/vscode-remote/containers/non-root-user for details.
ARG USERNAME=feelpp
ARG USER_UID=1001
ARG USER_GID=$USER_UID

# Configure apt and install packages
RUN apt-get update \
    && apt-get -y install --no-install-recommends apt-utils dialog 2>&1 \
    # \
    # Verify git, process tools, lsb-release (useful for CLI installs) installed\
    && apt-get -y install git git-lfs nano vim-nox iproute2 procps lsb-release \
    #\
    # Install C++ tools\
    && apt-get -y install build-essential \
    && apt-get -y install g++ cmake \
    #\
    && apt-get -y install python3-minimal libpython3-dev swig \
    && apt-get -y install python-is-python3 python3-pip python3-jinja2 python3-venv \
    && apt-get -y install python3-autopep8 black yapf3 python3-bandit flake8 pydocstyle pylint python3-pytest mypy \
    && apt-get -y install python3-nlopt python3-tabulate python3-yaml \
    && apt-get -y install python3-statsmodels \
    && apt-get -y install python3-matplotlib texlive-latex-base texlive-latex-extra dvipng \
    && apt-get -y install python3-pandas python3-seaborn \
    && apt-get -y install python3-numpy python3-scipy \
    && apt-get -y install python3-xmltodict \
    && apt-get -y install apt-file \
    && apt-file update \
    #\
    # Create a non-root user to use if preferred - see https://aka.ms/vscode-remote/containers/non-root-user.\
    && groupadd --gid $USER_GID $USERNAME \
    && useradd -s /bin/bash --uid $USER_UID --gid $USER_GID -m $USERNAME \
    # [Optional] Add sudo support for the non-root user
    && apt-get install -y sudo \
    && if [ "$(lsb_release -cs)" = "focal" ]; then echo "Set disable_coredump false" > /etc/sudo.conf; fi \
    && echo $USERNAME ALL=\(root\) NOPASSWD:ALL > /etc/sudoers.d/$USERNAME\
    && chmod 0440 /etc/sudoers.d/$USERNAME \
    # add github ssh key
    && mkdir -p ~$USERNAME/.ssh/ \
    && ssh-keyscan github.com >> ~$USERNAME/.ssh/known_hosts \
    && chown -R $USERNAME.$USER_GID ~$USERNAME/.ssh

# Install python_magnetgeo from the git submodule into a dedicated virtualenv
# in the user's home (replaces the python3-magnetgeo debian package so the
# container tracks the same branch as the repo's python_magnetgeo submodule)
COPY python_magnetgeo /tmp/python_magnetgeo
RUN python3 -m venv /home/$USERNAME/magnetgeo-venv \
    && /home/$USERNAME/magnetgeo-venv/bin/pip install --no-cache-dir --upgrade pip \
    && /home/$USERNAME/magnetgeo-venv/bin/pip install --no-cache-dir /tmp/python_magnetgeo \
    && rm -rf /tmp/python_magnetgeo \
    && chown -R $USERNAME:$USER_GID /home/$USERNAME/magnetgeo-venv

# Install latest gmsh dev version (support for BoundingBox) ?
RUN apt-get -y install libglu1-mesa libfltk-gl1.3

# how to properly add python3-gmsh??

# Clean up
RUN apt-get autoremove -y \
    && apt-get clean -y \
    && rm -rf /var/lib/apt/lists/*

# Switch back to dialog for any ad-hoc use of apt-get
ENV DEBIAN_FRONTEND=dialog


# add motd see https://gist.github.com/ashgillman/a6aa7a5afc9e146a65fb
RUN echo '[ ! -z "$TERM" -a -r /etc/motd ] && cat /etc/issue && cat /etc/motd' \
    >> /etc/bash.bashrc \
    ; echo "\
    ===================================================================\n\
    = Python MagnetRun Docker container                               =\n\
    ===================================================================\n\
    \n\
    * python_magnetgeo (from the python_magnetgeo submodule) is preinstalled\n\
    in ~/magnetgeo-venv, active by default on login shells.\n\
    \n\
    * To create your own virtual env for this project:\n\
    python -m venv ./magnetgmsh-env\n\
    * To start the virtual env:\n\
    source ./magnetgmsh-env/bin/activate\n\
    (then: pip install -e ../python_magnetgeo to reuse the submodule checkout)\n\
    \n\
    * To quit the virtual env:\n\
    deactivate\n"\
    > /etc/motd

# Switch to USERNAME
USER ${USERNAME}
ENV HOME=/home/feelpp
ENV PATH="/home/${USERNAME}/magnetgeo-venv/bin:${PATH}"

# set alias, OpenMP Threads and OpenBLAS (threads should be 1 to ensure performance)
RUN echo "alias cp='cp -i'" > $HOME/.bash_aliases && \
    echo "alias egrep='egrep --color=auto'" >> $HOME/.bash_aliases && \
    echo "alias fgrep='fgrep --color=auto'" >> $HOME/.bash_aliases && \
    echo "alias grep='grep --color=auto'" >> $HOME/.bash_aliases && \
    echo "alias ls='ls --color=auto'" >> $HOME/.bash_aliases && \
    echo "alias mv='mv -i'" >> $HOME/.bash_aliases && \
    echo "alias rm='rm -i'" >> $HOME/.bash_aliases

WORKDIR /home/${USERNAME}
CMD ["bash"]
