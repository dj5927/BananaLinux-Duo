// SPDX-License-Identifier: MIT
// Fixed Qt6 Widgets diagnostic, not a generic emulator/application launcher.
#include <QApplication>
#include <QByteArray>
#include <QElapsedTimer>
#include <QKeyEvent>
#include <QMouseEvent>
#include <QPainter>
#include <QTimer>
#include <QWidget>
#include <QWindow>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <initializer_list>
#include <sys/stat.h>
#include <unistd.h>

namespace {
bool generation(const QByteArray &s) {
    if(s.size()!=32)return false;
    bool nonzero=false;
    for(char c:s){if(!((c>='0'&&c<='9')||(c>='a'&&c<='f')))return false;nonzero|=c!='0';}
    return nonzero;
}
int dimension(const char *name){
    const QByteArray s=qgetenv(name);
    if(s.isEmpty()||s.size()>4)return 0;
    int n=0;
    for(char c:s){if(c<'0'||c>'9')return 0;n=n*10+c-'0';}
    return n>=1&&n<=2048?n:0;
}
bool private_runtime(const QByteArray &gen){
    const QByteArray expected="/run/banana/qt-"+gen;
    if(qgetenv("XDG_RUNTIME_DIR")!=expected||qgetenv("WAYLAND_DISPLAY")!="wayland-banana-qt")return false;
    struct stat st{};
    return !lstat(expected.constData(),&st)&&S_ISDIR(st.st_mode)&&st.st_uid==getuid()&&(st.st_mode&07777)==0700;
}
class Diagnostic final : public QWidget {
    bool changed=false;
public:
    explicit Diagnostic(QWidget *parent=nullptr):QWidget(parent){setWindowTitle(QStringLiteral("Banana Qt6 Widgets"));setFocusPolicy(Qt::StrongFocus);}
protected:
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        const int h=height(),w=width();
        // Deliberately exact software-painted bands. Sample away from text,
        // cursor and centre toggle. Not QWidget render-buffer self-readback.
        p.fillRect(0,0,w,h/3,QColor(24,56,96));
        p.fillRect(0,h/3,w,h/3,QColor(216,40,60));
        p.fillRect(0,2*(h/3),w,h-2*(h/3),QColor(35,170,90));
        p.fillRect(w/3,h/3,w/3,h/3,changed?QColor(245,220,65):QColor(42,42,42));
        p.setPen(Qt::white);
        p.drawText(QRect(w/4,0,w/2,h/3),Qt::AlignCenter,QStringLiteral("Banana Qt6"));
    }
    void keyPressEvent(QKeyEvent *e) override {
        if(e->isAutoRepeat()){e->accept();return;}
        const char *label=nullptr;
        switch(e->key()){
            case Qt::Key_Up:label="up";break;case Qt::Key_Down:label="down";break;
            case Qt::Key_Left:label="left";break;case Qt::Key_Right:label="right";break;
            case Qt::Key_Return:case Qt::Key_Enter:label="confirm";break;
            case Qt::Key_Tab:label="tab";break;case Qt::Key_Backtab:label="backtab";break;
            case Qt::Key_Escape:
                std::puts("BANANA_QT_DIAG_INPUT cancel");std::fflush(stdout);e->accept();close();return;
            default:e->ignore();return;
        }
        changed=!changed;update();std::printf("BANANA_QT_DIAG_INPUT %s\n",label);std::fflush(stdout);e->accept();
    }
    void mousePressEvent(QMouseEvent *e) override {
        if(e->button()!=Qt::LeftButton){e->ignore();return;}
        changed=!changed;update();std::puts("BANANA_QT_DIAG_INPUT pointer-left");std::fflush(stdout);e->accept();
    }
};
}

int main(int argc,char **argv){
    const QByteArray gen=qgetenv("BANANA_QT_GENERATION");
    const int w=dimension("BANANA_QT_WIDTH"),h=dimension("BANANA_QT_HEIGHT");
    if(argc!=1||!generation(gen)||!w||!h||static_cast<qint64>(w)*h*4>8*1024*1024||
       !private_runtime(gen)||qgetenv("QT_QPA_PLATFORM")!="wayland"||
       qgetenv("QT_DEBUG_PLUGINS")!="1"||qgetenv("WAYLAND_DEBUG")!="1")return 78;
    for(const char *name:{"DISPLAY","WAYLAND_SOCKET","QT_PLUGIN_PATH","QT_QPA_PLATFORM_PLUGIN_PATH",
                          "LD_PRELOAD","LD_AUDIT","LD_LIBRARY_PATH"})
        if(qEnvironmentVariableIsSet(name))return 78;
    QApplication app(argc,argv);
    if(app.platformName()!=QStringLiteral("wayland")||std::strcmp(qVersion(),"6.12.1"))return 78;
    Diagnostic window;
    window.resize(w,h);window.showFullScreen();
    QElapsedTimer elapsed;elapsed.start();
    QTimer verify;
    verify.setInterval(20);
    QObject::connect(&verify,&QTimer::timeout,&app,[&]{
        if(window.windowHandle()&&window.windowHandle()->isExposed()&&window.width()==w&&window.height()==h&&
           window.devicePixelRatioF()==1.0){
            verify.stop();
            std::printf("BANANA_QT_DIAG_EXPOSED qt=6.12.1 qpa=wayland width=%d height=%d dpr=1 compositor_readback=pending physical=pending\n",w,h);
            std::fflush(stdout);
        }else if(elapsed.elapsed()>3000){verify.stop();app.exit(78);}
    });
    verify.start();
    return app.exec();
}

