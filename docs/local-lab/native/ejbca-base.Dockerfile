# LAB: arm64 base for keyfactor/ejbca-ce:8.2.0.1. Keyfactor publishes EJBCA for arm64 only from 9.3.7 on, and
# moving the lab's CA to 9.x would migrate its database. The official 8.2.0.1 image is one 305 MB base layer
# (AlmaLinux 8.8 with 174 packages and a jlink'd Java 11.0.21 in /usr/lib/jvm/java-11-slim) plus EJBCA and
# WildFly in /opt/keyfactor and the licences in /licenses. This file rebuilds the base for arm64: the same
# package names from the AlmaLinux 8.8 vault (the 8.8 updates, as in the original) and Temurin 11.0.21+9 cut
# to the same module list. rebase.py then puts the official /opt/keyfactor and /licenses layers on it unchanged:
#
#   docker build --platform linux/arm64 -t simpl-local/ejbca-base:8.2.0.1-arm64 -f native/ejbca-base.Dockerfile native
#   native/rebase.py keyfactor/ejbca-ce:8.2.0.1 --skip 1 --onto simpl-local/ejbca-base:8.2.0.1-arm64 \
#     --allow-x86 '/modules/system/layers/base/'     # WildFly's optional x86 natives (Artemis AIO, wildfly-openssl);
#                                                    # both fall back to Java, netty ships its own aarch64 library
# (build.sh does both). Base images from public.ecr.aws (the Docker Hub mirror there) to spare the pull limit.

FROM --platform=linux/arm64 public.ecr.aws/docker/library/eclipse-temurin:11.0.21_9-jdk AS jdk
# the module list of the official java-11-slim (its release file); modules this JDK lacks on arm64 are reported
RUN mods=""; for m in java.base java.compiler java.datatransfer java.xml java.prefs java.desktop java.instrument \
      java.logging java.management java.security.sasl java.naming java.rmi java.management.rmi java.net.http \
      java.scripting java.security.jgss java.transaction.xa java.sql java.sql.rowset java.xml.crypto java.se \
      java.smartcardio jdk.accessibility jdk.internal.vm.ci jdk.management jdk.unsupported jdk.internal.vm.compiler \
      jdk.aot jdk.charsets jdk.crypto.ec jdk.crypto.cryptoki jdk.dynalink jdk.httpserver jdk.internal.ed \
      jdk.internal.le jdk.internal.vm.compiler.management jdk.jdwp.agent jdk.jfr jdk.jsobject jdk.localedata \
      jdk.management.agent jdk.management.jfr jdk.naming.dns jdk.naming.ldap jdk.naming.rmi jdk.net jdk.pack \
      jdk.scripting.nashorn jdk.scripting.nashorn.shell jdk.sctp jdk.security.auth jdk.security.jgss jdk.xml.dom \
      jdk.zipfs; do \
      if java --list-modules | grep -q "^$m@"; then mods="$mods,$m"; else echo "not in this JDK: $m"; fi; done; \
    jlink --add-modules "${mods#,}" --strip-debug --no-man-pages --no-header-files --compress=2 --output /java-11-slim

FROM --platform=linux/arm64 public.ecr.aws/docker/library/almalinux:8.8-minimal
RUN printf '%s\n' '[vault-baseos]' 'name=AlmaLinux 8.8 BaseOS (vault)' \
      'baseurl=https://vault.almalinux.org/8.8/BaseOS/$basearch/os/' 'gpgcheck=1' \
      'gpgkey=file:///etc/pki/rpm-gpg/RPM-GPG-KEY-AlmaLinux' \
      '[vault-appstream]' 'name=AlmaLinux 8.8 AppStream (vault)' \
      'baseurl=https://vault.almalinux.org/8.8/AppStream/$basearch/os/' 'gpgcheck=1' \
      'gpgkey=file:///etc/pki/rpm-gpg/RPM-GPG-KEY-AlmaLinux' > /etc/yum.repos.d/vault-8.8.repo \
 && microdnf --disablerepo='*' --enablerepo='vault-*' upgrade -y \
 && microdnf --disablerepo='*' --enablerepo='vault-*' install -y \
      acl almalinux-release audit-libs basesystem bash brotli bzip2-libs ca-certificates chkconfig \
      coreutils-single cpio cracklib cracklib-dicts crypto-policies crypto-policies-scripts \
      cryptsetup-libs curl cyrus-sasl-lib dbus dbus-common dbus-daemon dbus-libs dbus-tools device-mapper \
      device-mapper-libs diffutils dracut elfutils-debuginfod-client elfutils-default-yama-scope \
      elfutils-libelf elfutils-libs expat file file-libs filesystem findutils gawk gdbm gdbm-libs gettext \
      gettext-libs glib2 glibc glibc-common glibc-minimal-langpack gmp gnupg2 gnutls \
      gobject-introspection gpgme grep grub2-common grub2-tools grub2-tools-minimal grubby gzip hardlink \
      info json-c kbd kbd-legacy kbd-misc keyutils-libs kmod kmod-libs kpartx krb5-libs langpacks-en \
      libacl libaio libarchive libassuan libattr libblkid libcap libcap-ng libcom_err libcroco libcurl \
      libdb libdb-utils libdnf libfdisk libffi libgcc libgcrypt libgomp libgpg-error libidn2 libkcapi \
      libkcapi-hmaccalc libksba libmodulemd libmount libnghttp2 libnsl2 libpeas libpsl libpwquality \
      librepo libseccomp libselinux libsemanage libsepol libsigsegv libsmartcols libsolv libssh \
      libssh-config libstdc++ libtasn1 libtirpc libunistring libusbx libutempter libuuid libverto \
      libxcrypt libxkbcommon libxml2 libyaml libzstd lua-libs lz4-libs memstrack microdnf mpfr \
      ncurses-base ncurses-libs nettle npth nspr nss nss-softokn nss-softokn-freebl nss-sysinit nss-util \
      openldap openssl-libs os-prober p11-kit p11-kit-trust pam pcre pcre2 pigz platform-python \
      platform-python-pip platform-python-setuptools popt procps-ng publicsuffix-list-dafsa python3-libs \
      python3-pip-wheel python3-setuptools-wheel readline rootfiles rpm rpm-libs sed setup shadow-utils \
      sqlite-libs systemd systemd-libs systemd-pam systemd-udev tzdata util-linux which xkeyboard-config \
      xz xz-libs zlib \
 && microdnf clean all && rm /etc/yum.repos.d/vault-8.8.repo
COPY --from=jdk /java-11-slim /usr/lib/jvm/java-11-slim
# java and keytool on the PATH through /etc/alternatives, linked by hand as in the original
RUN ln -s /usr/lib/jvm/java-11-slim /usr/lib/jvm/jre \
 && for t in java keytool; do ln -s /usr/lib/jvm/jre/bin/$t /etc/alternatives/$t && ln -s /etc/alternatives/$t /usr/bin/$t; done
ENV JAVA_HOME=/usr/lib/jvm/java-11-slim
