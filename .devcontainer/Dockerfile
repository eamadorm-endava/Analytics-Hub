FROM debian:trixie

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        procps \
        ca-certificates \
        curl \
        wget \
        git \
        bash \
        sudo \
        tar \
        gzip \
        unzip \
        openssh-client \
        build-essential \
        libpq-dev \
        python3-dev \
    && rm -rf /var/lib/apt/lists/*