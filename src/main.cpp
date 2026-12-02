#include <Geode/Geode.hpp>
#include <Geode/modify/EditorUI.hpp>

#ifdef GEODE_IS_WINDOWS
#include <Windows.h>
#endif

using namespace geode::prelude;

// Reads the physical mouse button state straight from the OS, so no hook on GD's
// mouse callback is needed. Only counts while the Geometry Dash window is focused.
static bool isPanButtonDown() {
#ifdef GEODE_IS_WINDOWS
	DWORD fgPid = 0;
	GetWindowThreadProcessId(GetForegroundWindow(), &fgPid);
	if (fgPid != GetCurrentProcessId()) return false;

	bool useMiddle = Mod::get()->getSettingValue<std::string>("pan-button") == "Middle Click";
	int vk = useMiddle ? VK_MBUTTON : VK_RBUTTON;
	return (GetAsyncKeyState(vk) & 0x8000) != 0;
#else
	return false; // Windows only for now
#endif
}

class $modify(PanEditorUI, EditorUI) {
	struct Fields {
		bool panning = false;
		CCPoint lastMouse = CCPointZero;
	};

	bool init(LevelEditorLayer* editorLayer) {
		if (!EditorUI::init(editorLayer)) return false;
		this->schedule(schedule_selector(PanEditorUI::panTick), 0.f);
		return true;
	}

	void panTick(float) {
		CCPoint mouse = geode::cocos::getMousePos();

		if (!isPanButtonDown()) {
			m_fields->panning = false;
			return;
		}

		if (!m_fields->panning) {
			// drag just started
			m_fields->panning = true;
			m_fields->lastMouse = mouse;
			return;
		}

		CCPoint delta = mouse - m_fields->lastMouse;
		m_fields->lastMouse = mouse;
		if (delta.x == 0.f && delta.y == 0.f) return;

		float speed = static_cast<float>(Mod::get()->getSettingValue<double>("speed"));
		if (Mod::get()->getSettingValue<bool>("invert")) speed = -speed;

		auto objLayer = m_editorLayer->m_objectLayer;
		objLayer->setPosition(objLayer->getPosition() + delta * speed);
	}
};
