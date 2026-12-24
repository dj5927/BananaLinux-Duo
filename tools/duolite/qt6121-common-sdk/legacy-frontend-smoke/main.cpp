// SPDX-License-Identifier: MIT
#include <QCoreApplication>
#include <QGuiApplication>
#include <QNetworkAccessManager>
#include <QNetworkRequest>
#include <QTranslator>
#include <QWidget>
#include <QWindow>
#include <qpa/qplatformnativeinterface.h>
#include <cstdio>
// Force the real legacy QPA API through the compiler and linker, but do not
// open a window, call the native interface or connect to any network in QA.
static bool legacy_api_probe(QWidget *widget) {
    QPlatformNativeInterface *pni = QGuiApplication::platformNativeInterface();
    if (!pni || !widget->windowHandle()) return false;
    return pni->nativeResourceForWindow("display", widget->windowHandle()) &&
           pni->nativeResourceForWindow("surface", widget->windowHandle());
}
// Keep the ABI reference live without invoking the physical path.
static bool (*volatile abi_probe)(QWidget *) = legacy_api_probe;
int main(int argc, char **argv) {
    if (!abi_probe) return 1;
    if (argc != 2 || QByteArray(qVersion()) != "6.12.1") return 2;
    QCoreApplication app(argc, argv);
    QTranslator translator;
    if (!translator.load(QString::fromLocal8Bit(argv[1]))) return 3;
    app.installTranslator(&translator);
    if (QCoreApplication::translate("DuoLegacyQa", "Ready") !=
        QString::fromUtf8("\xEC\xA4\x80\xEB\xB9\x84")) return 4;
    QNetworkAccessManager network;
    QNetworkRequest request(QUrl(QStringLiteral("https://invalid.example/")));
    if (request.url().host() != QStringLiteral("invalid.example")) return 5;
    std::puts("QT6121_LEGACY_FRONTEND_CONTRACT_OK qt=6.12.1 qpa=compile_link network=local_object qm=ko physical=no");
}
