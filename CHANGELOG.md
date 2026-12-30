# BCR Backend Changelog

Reflecting any significant changes per [keep a changelog](https://keepachangelog.com/en/1.1.0/) approach.

## [v1.2] - 2026-12-30

### Added
- Added coverage-based energy shields that absorb damage and regenerate during battles.
- Added Flak Cannon and EMP Missile weapons, plus Machine Gun Bot v2.0 and Flak Cannon Bot v1.0 design templates.

### Changed
- Battle damage and targeting now account for shield points, including shield-only damage and scatter splash damage.
- Weapon data now specifies affected damage points and uses structured `damage.splash.params` objects.
- System-user provisioning uses the updated bot templates, and league provisioning selects each system user's design with the highest slot.
- Battle-grid calculations now use each bot's hull grid size instead of global value - step towards multiple hull types.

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

### Added
- Initial public release of OSS version.


[Unreleased]: https://github.com/bot-clash-reassembled/bcr-backend/compare/v1.2...HEAD
[v1.2]: https://github.com/bot-clash-reassembled/bcr-backend/compare/v1.1...v1.2
[v1.1]: https://github.com/bot-clash-reassembled/bcr-backend/compare/v1.0.1...v1.1
[v1.0.1]: https://github.com/bot-clash-reassembled/bcr-backend/compare/v1.0...v1.0.1
[v1.0]: https://github.com/bot-clash-reassembled/bcr-backend/releases/tag/v1.0
