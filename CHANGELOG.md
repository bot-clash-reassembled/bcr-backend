# BCR Backend Changelog

Reflecting any significant changes per [keep a changelog](https://keepachangelog.com/en/1.1.0/) approach.


## [v1.1] - 2026-12-13

### Added
- Login via GitHub was implemented.

### Changed
- Reworked models in `models/user` module to better accommodate multiple auth providers.

### Deprecated
- `User.telegram_*` model fields are deprecated and will be removed in the next release after current. These fields will be kept in the current release for backward compatibility & ease of possible rollback.


## [v1.0.1] - 2026-11-22

### Fixed
- Added missing `part.category` property to design templates what caused false positive change detection in bot designer.


## [v1.0] - 2026-11-22

Initial public release of OSS version.
