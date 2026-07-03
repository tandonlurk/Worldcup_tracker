from .base import DataProvider


def build_provider(name: str) -> DataProvider:
    if name == "sample":
        from .sample import SampleProvider

        return SampleProvider()
    if name == "api_football":
        from .api_football import ApiFootballProvider

        return ApiFootballProvider()
    raise ValueError(f"unknown provider {name!r} (expected 'sample' or 'api_football')")
