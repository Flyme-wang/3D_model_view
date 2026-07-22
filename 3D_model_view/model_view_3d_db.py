"""AFX data dialog for the 3D Model View plugin."""

from abaqusGui import *
from abaqusConstants import *


class ModelView3DDB(AFXDataDialog):
    ID_BROWSE = AFXDataDialog.ID_LAST + 1
    ID_APPLY_STANDARD = AFXDataDialog.ID_LAST + 2
    ID_RECOMPUTE = AFXDataDialog.ID_LAST + 3
    ID_RESTORE = AFXDataDialog.ID_LAST + 4
    ID_SAVE_PROFILE = AFXDataDialog.ID_LAST + 5
    ID_LOAD_PROFILE = AFXDataDialog.ID_LAST + 6

    def __init__(self, form):
        AFXDataDialog.__init__(
            self,
            form,
            "3D Model View",
            0,
            DIALOG_ACTIONS_SEPARATOR | DIALOG_ACTIONS_RIGHT,
        )
        self.form = form
        self.file_selector = None

        source_box = FXGroupBox(
            self,
            "ODB source",
            FRAME_GROOVE | LAYOUT_FILL_X,
        )
        FXCheckButton(
            source_box,
            "Use active ODB (recommended)",
            form.useActiveKw,
            0,
        )
        path_row = FXHorizontalFrame(source_box, LAYOUT_FILL_X)
        self.path_field = AFXTextField(
            path_row,
            42,
            "ODB path:",
            form.odbPathKw,
            0,
            LAYOUT_FILL_X,
        )
        self.browse_button = FXButton(
            path_row,
            "Browse...",
            None,
            self,
            self.ID_BROWSE,
        )
        FXMAPFUNC(
            self,
            SEL_COMMAND,
            self.ID_BROWSE,
            ModelView3DDB.onCmdBrowse,
        )

        view_box = FXGroupBox(
            self,
            "View orientation",
            FRAME_GROOVE | LAYOUT_FILL_X,
        )
        view_combo = AFXComboBox(
            view_box,
            24,
            7,
            "Orientation:",
            form.viewNameKw,
            0,
        )
        view_combo.setEditable(False)
        view_combo.appendItem(text="Standard (oblique)")
        view_combo.appendItem(text="XY")
        view_combo.appendItem(text="YX")
        view_combo.appendItem(text="XZ")
        view_combo.appendItem(text="ZX")
        view_combo.appendItem(text="YZ")
        view_combo.appendItem(text="ZY")

        crop_box = FXGroupBox(
            self,
            "Mesh-independent XY crop",
            FRAME_GROOVE | LAYOUT_FILL_X,
        )
        AFXTextField(
            crop_box,
            12,
            "Retain X through ratio:",
            form.xMaxRatioKw,
            0,
        )
        AFXTextField(
            crop_box,
            12,
            "Retain Y from ratio:",
            form.yMinRatioKw,
            0,
        )
        FXLabel(
            crop_box,
            "Default: X <= midpoint, Y >= midpoint, all Z.\n"
            "Elements are classified by centroid after each remesh.",
            None,
            JUSTIFY_LEFT,
        )

        profile_box = FXGroupBox(
            self,
            "Saved profile",
            FRAME_GROOVE | LAYOUT_FILL_X,
        )
        AFXTextField(
            profile_box,
            32,
            "Profile name:",
            form.profileNameKw,
            0,
            LAYOUT_FILL_X,
        )

        for label, message_id in (
            ("Apply Standard View", self.ID_APPLY_STANDARD),
            ("Recompute Region", self.ID_RECOMPUTE),
            ("Restore Full Model", self.ID_RESTORE),
            ("Save Profile", self.ID_SAVE_PROFILE),
            ("Load Profile", self.ID_LOAD_PROFILE),
        ):
            self.appendActionButton(label, self, message_id)
            FXMAPFUNC(self, SEL_COMMAND, message_id, AFXDataDialog.onCmdApply)
        self.appendActionButton(self.CANCEL)

    def processUpdates(self):
        if self.form.useActiveKw.getValue():
            self.path_field.disable()
            self.browse_button.disable()
        else:
            self.path_field.enable()
            self.browse_button.enable()

    def onCmdBrowse(self, sender, sel, ptr):
        if self.file_selector is None:
            self.file_selector = AFXFileSelectorDialog(
                self,
                "Select Abaqus Output Database",
                self.form.odbPathKw,
                None,
                AFXSELECTFILE_EXISTING,
                "Output Database (*.odb)\nAll Files (*.*)",
                AFXIntTarget(0),
            )
            self.file_selector.setReadOnlyPatterns("*.odb")
            self.file_selector.create()
        self.file_selector.showModal()
        return 1
