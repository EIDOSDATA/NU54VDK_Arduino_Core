/**
 * @file MatterBuild.ino
 * @brief 서버 시작, 상태 확인, 등록 창 요청과 사용자 콜백을 링크하는 빌드 전용 스케치입니다.
 */
#include <NUCODE_Matter.h>

using nucode::Matter;
using nucode::matter::Command;

static bool running;
static volatile bool attached;
static volatile bool eligible;

/** @brief 확인한 상태만 기록합니다. 실제 이미지 확정은 호출하지 않습니다. */
static void handleEvent(const nucode::matter::Event &event, void *)
{
    attached = event.status.network.attached;
    if (event.type == nucode::matter::EventType::command_complete &&
        event.command == Command::check_image)
    {
        eligible = event.image.eligible;
    }
}

/** @brief 권한이 없는 기기에서는 초기화 실패를 유지합니다. */
void setup()
{
    running = Matter::begin();
    Matter::onEvent(handleEvent);
    if (running)
    {
        Matter::request(Command::refresh);
        Matter::request(Command::check_image);
        if (Matter::status().network.fabrics == 0)
        {
            Matter::request(Command::open_commissioning);
        }
    }
}

/** @brief 스케치 스레드의 콜백 처리와 반복 실행을 확인합니다. */
void loop()
{
    Matter::poll();
    delay(running ? 100 : 1000);
}
