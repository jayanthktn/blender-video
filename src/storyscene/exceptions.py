class StorySceneError(Exception):
    """Base application error."""


class ConfigError(StorySceneError):
    pass


class BriefParseError(StorySceneError):
    pass


class ValidationError(StorySceneError):
    pass


class AssetError(StorySceneError):
    pass


class BlenderError(StorySceneError):
    pass


class VersionError(StorySceneError):
    pass