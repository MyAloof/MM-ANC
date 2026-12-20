// Gazebo Classic client only. Read an atomic preview from this GUI session.
// No Gazebo world, pose or contact data are used to draw detections.
#include <gazebo/gui/GuiPlugin.hh>
#include <gazebo/gui/GuiIface.hh>
#include <gazebo/gui/MainWindow.hh>
#include <QTimer>
#include <QJsonDocument>
#include <QJsonObject>
#include <QTabWidget>
#include <QFile>
#include <QLabel>
#include <QVBoxLayout>
#include <QPointer>

namespace gazebo {
class VisionPanel final : public GUIPlugin {
  QString path;
  QPointer<QWidget> page;
  QLabel *live=nullptr,*score=nullptr,*stamp=nullptr,*pick=nullptr,*lock=nullptr,*position=nullptr,*task=nullptr;
  int serial=-1;
  static void frame(QLabel *label, const QString &encoded) {
    if (encoded.isEmpty()) {label->setText("Awaiting observation");return;}
    QImage im=QImage::fromData(QByteArray::fromBase64(encoded.toLatin1()));
    if (!im.isNull()) label->setPixmap(QPixmap::fromImage(im).scaled(label->size(), Qt::KeepAspectRatio, Qt::SmoothTransformation));
  }
  void refresh() {
    if (!page) {
      auto main=gui::get_main_window();
      if (!main) return;
      QTabWidget *tabs=nullptr;
      for(auto tab:main->findChildren<QTabWidget*>())
        if(tab->count()>1 && tab->tabText(0).contains("World",Qt::CaseInsensitive)){tabs=tab;break;}
      if(!tabs) return;
      page=new QWidget(tabs);
      page->setObjectName("mmancVision");
      page->setStyleSheet("#mmancVision{background-color:#101f32;} #mmancVision QLabel{background:transparent;}");
      auto col=new QVBoxLayout(page);
      col->setContentsMargins(6,12,6,10);col->setSpacing(6);
      auto text=[&](QString s,bool title=false) {
        auto label=new QLabel(s,page);
        label->setStyleSheet(title?"color:#85efcb;font:bold 14px 'DejaVu Sans';":"color:#edf4fa;font:13px 'DejaVu Sans';");
        label->setAlignment(Qt::AlignCenter);
        label->setMinimumHeight(21);
        label->setSizePolicy(QSizePolicy::Ignored,QSizePolicy::Preferred);
        col->addWidget(label);return label;
      };
      auto picture=[&]() {
        auto l=text("Awaiting observation");
        l->setStyleSheet("color:#91b2c9;background:#07121e;");
        l->setFixedHeight(171);return l;
      };
      text("YOLOv8n   /   WRIST RGB",true);
      stamp=text("Waiting for camera");live=picture();score=text("");
      col->addSpacing(12);
      text("PICK FRAME   /   RGB-D",true);
      lock=text("No frame selected");pick=picture();position=text("");
      position->setMinimumHeight(48);col->addStretch();
      task=text("Ready",true);
      int index=tabs->insertTab(0,page,"YOLO");
      tabs->setCurrentIndex(index);
    }
    QFile f(path);
    if(!f.open(QIODevice::ReadOnly))return;
    const auto msg=QJsonDocument::fromJson(f.readAll()).object();
    if(msg.isEmpty()||msg.value("serial").toInt()==serial)return;
    serial=msg.value("serial").toInt();
    stamp->setText(msg.value("stamp").toString());score->setText(msg.value("score").toString());
    lock->setText(msg.value("lock").toString());position->setText(msg.value("position").toString());
    task->setText(msg.value("task").toString());
    frame(live,msg.value("live").toString());frame(pick,msg.value("pick").toString());
  }
public:
  void Load(sdf::ElementPtr) override {
    setFixedSize(1,1);setAttribute(Qt::WA_TransparentForMouseEvents);
    path=QString::fromLocal8Bit(qgetenv("MMANC_TEMP"))+"/vision.json";
    auto t=new QTimer(this);connect(t,&QTimer::timeout,this,[this](){refresh();});t->start(55);
  }
};
GZ_REGISTER_GUI_PLUGIN(VisionPanel)
}
