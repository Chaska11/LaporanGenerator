from sqlalchemy.orm import Session

from database import db
from models.app_setting import AppSetting

DEFAULT_OUTPUT_FOLDER_KEY = "default_output_folder"
LIBREOFFICE_PATH_KEY = "libreoffice_path"


class AppSettingsRepository:
    def get(self, key: str) -> str:
        with db.get_session() as session:
            setting = session.get(AppSetting, key)
            return setting.value if setting else ""

    def set(self, key: str, value: str, session: Session | None = None) -> None:
        if session is None:
            with db.get_session() as session:
                self._set(session, key, value)
                session.commit()
        else:
            self._set(session, key, value)

    @staticmethod
    def _set(session: Session, key: str, value: str) -> None:
        setting = session.get(AppSetting, key)
        if setting is None:
            setting = AppSetting(key=key, value=value)
            session.add(setting)
        else:
            setting.value = value

    def get_default_output_folder(self) -> str:
        return self.get(DEFAULT_OUTPUT_FOLDER_KEY)

    def set_default_output_folder(self, folder: str, session: Session | None = None) -> None:
        self.set(DEFAULT_OUTPUT_FOLDER_KEY, folder, session)

    def get_libreoffice_path(self) -> str:
        return self.get(LIBREOFFICE_PATH_KEY)

    def set_libreoffice_path(self, path: str, session: Session | None = None) -> None:
        self.set(LIBREOFFICE_PATH_KEY, path, session)
