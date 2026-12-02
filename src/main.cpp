#include <Geode/Geode.hpp>
#include <Geode/modify/EditorUI.hpp>
#include <Geode/modify/CCEGLView.hpp>

using namespace geode::prelude;

// Shared state: which mouse buttons are currently held.
// GD's cocos mouse delegate doesn't expose the middle button, so we watch the raw GLFW callback.
static bool g_middleDown = false;
static bool g_rightDown = false;

#ifdef GEODE_IS_DESKTOP
class $modify(PanEGLView, CCEGLView) {
	void onGLFWMouseCallBack(GLFWwindow* window, int button, int action, int mods) {
		if (button == GLFW_MOUSE_BUTTON_MIDDLE) g_middleDown = (action == GLFW_PRESS);
		if (button == GLFW_MOUSE_BUTTON_RIGHT) g_rightDown = (action == GLFW_PRESS);
		CCEGLView::onGLFWMouseCallBack(window, button, action, mods);
	}
};
#endif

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
		auto fields = m_fields.self();

		bool useMiddle = Mod::get()->getSettingValue<std::string>("pan-button") == "Middle Click";
		bool held = useMiddle ? g_middleDown : g_rightDown;

		CCPoint mouse = geode::cocos::getMousePos();

		if (!held) {
			fields->panning = false;
			return;
		}

		if (!fields->panning) {
			// drag just started
			fields->panning = true;
			fields->lastMouse = mouse;
			return;
		}

		CCPoint delta = mouse - fields->lastMouse;
		fields->lastMouse = mouse;
		if (delta.x == 0.f && delta.y == 0.f) return;

		float speed = static_cast<float>(Mod::get()->getSettingValue<double>("speed"));
		if (Mod::get()->getSettingValue<bool>("invert")) speed = -speed;

		auto objLayer = m_editorLayer->m_objectLayer;
		objLayer->setPosition(objLayer->getPosition() + delta * speed);
	}
};
