"""AFX form for the 3D Model View plugin."""

from abaqusGui import *

from model_view_3d_db import ModelView3DDB


class ModelView3DForm(AFXForm):
    def __init__(self, owner):
        AFXForm.__init__(self, owner)
        self.cmd = AFXGuiCommand(
            self,
            "dispatch_action",
            "model_view_3d_kernel",
            True,
        )
        self.actionKw = AFXStringKeyword(self.cmd, "action", True, "apply")
        self.useActiveKw = AFXBoolKeyword(
            self.cmd,
            "use_active",
            AFXBoolKeyword.TRUE_FALSE,
            True,
            True,
        )
        self.odbPathKw = AFXStringKeyword(self.cmd, "odb_path", True, "")
        self.viewNameKw = AFXStringKeyword(
            self.cmd,
            "view_name",
            True,
            "Standard (oblique)",
        )
        self.xMaxRatioKw = AFXFloatKeyword(
            self.cmd, "x_max_ratio", True, 0.5
        )
        self.yMinRatioKw = AFXFloatKeyword(
            self.cmd, "y_min_ratio", True, 0.5
        )
        self.profileNameKw = AFXStringKeyword(
            self.cmd,
            "profile_name",
            True,
            "Upper Left Quarter",
        )

    def getFirstDialog(self):
        self.cmd.setKeywordValuesToDefaults()
        return ModelView3DDB(self)

    def doCustomChecks(self):
        dialog = self.getCurrentDialog()
        button_id = self.getPressedButtonId()
        actions = {
            dialog.ID_APPLY_STANDARD: "apply",
            dialog.ID_RECOMPUTE: "recompute",
            dialog.ID_RESTORE: "restore",
            dialog.ID_SAVE_PROFILE: "save",
            dialog.ID_LOAD_PROFILE: "load",
        }
        self.actionKw.setValue(actions.get(button_id, "apply"))
        if not self.useActiveKw.getValue() and not self.odbPathKw.getValue().strip():
            showAFXErrorDialog(
                getAFXApp().getAFXMainWindow(),
                "Choose an ODB file or enable Use active ODB.",
            )
            return False
        x_ratio = self.xMaxRatioKw.getValue()
        y_ratio = self.yMinRatioKw.getValue()
        if not 0.0 <= x_ratio <= 1.0 or not 0.0 <= y_ratio <= 1.0:
            showAFXErrorDialog(
                getAFXApp().getAFXMainWindow(),
                "X and Y crop ratios must be between 0 and 1.",
            )
            return False
        if self.actionKw.getValue() in ("save", "load"):
            if not self.profileNameKw.getValue().strip():
                showAFXErrorDialog(
                    getAFXApp().getAFXMainWindow(),
                    "Enter a profile name.",
                )
                return False
        return True
