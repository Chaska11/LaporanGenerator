from sqlalchemy import select

from database import db
from models.app_setting import AppSetting

DEFAULT_OUTPUT_FOLDER_KEY = "default_output_folder"


class AppSettingsRepository:
    def get(self, key: str) -> str:
        with db.get_session() as session:
            setting = session.get(AppSetting, key)
            return setting.value if setting else ""

    def set(self, key: str, value: str) -> None:
        with db.get_session() as session:
            setting = session.get(AppSetting, key)
            if setting is None:
                setting = AppSetting(key=key, value=value)
                session.add(setting)
            else:
                setting.value = value
            session.commit()

    def get_default_output_folder(self) -> str:
        return self.get(DEFAULT_OUTPUT_FOLDER_KEY)

    def set_default_output_folder(self, folder: str) -> None:
        self.set(DEFAULT_OUTPUT_FOLDER_KEY, folder)
