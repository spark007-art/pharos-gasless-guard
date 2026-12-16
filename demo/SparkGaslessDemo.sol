// SPDX-License-Identifier: MIT
pragma solidity ^0.8.26;

/// @title SparkGaslessDemo
/// @notice Minimal gasless demo app for the Build Gasless on Pharos
///         challenge (Atlantic Testnet). It exists so TargetedSponsor can
///         sponsor a real, rate-limited user action (`checkIn`) while the
///         Track 2 preflight guard in this repository predicts sponsor
///         decisions before signing.
/// @dev Deliberately boring by design:
///      - no value handling, no external calls, no loops, no token logic;
///      - one check-in per address per hour (per-sender limit);
///      - a global daily cap, so a sponsored pool cannot be drained by
///        volume even though TargetedSponsor has no per-sender quota;
///      - owner can pause check-ins (e.g. if sponsorship is abused).
contract SparkGaslessDemo {
    uint256 public constant COOLDOWN = 1 hours;
    uint256 public constant MAX_CHECKINS_PER_DAY = 1000;

    address public immutable owner;
    bool public paused;
    uint256 public totalCheckIns;

    mapping(address => uint256) public checkInsOf;
    mapping(address => uint256) public lastCheckInAt;
    mapping(uint256 => uint256) public checkInsOnDay;

    event CheckedIn(address indexed user, uint256 userCheckIns, uint256 totalCheckIns);
    event Paused(bool paused);

    error PausedError();
    error CooldownActive(uint256 retryAt);
    error DailyCapReached(uint256 day);
    error NotOwner();

    constructor() {
        owner = msg.sender;
    }

    /// @notice Record one gasless check-in for the caller.
    /// @dev Reverts while paused, during the caller's cooldown, or once
    ///      the global daily cap is reached. A reverting sponsored call
    ///      still burns sponsor quota, which is exactly what the
    ///      preflight guard in this repo is built to predict and avoid;
    ///      `canCheckIn` exposes the same decision read-only.
    function checkIn() external {
        if (paused) revert PausedError();
        uint256 last = lastCheckInAt[msg.sender];
        if (last != 0 && block.timestamp < last + COOLDOWN) {
            revert CooldownActive(last + COOLDOWN);
        }
        uint256 day = block.timestamp / 1 days;
        if (checkInsOnDay[day] >= MAX_CHECKINS_PER_DAY) {
            revert DailyCapReached(day);
        }
        lastCheckInAt[msg.sender] = block.timestamp;
        checkInsOnDay[day] += 1;
        totalCheckIns += 1;
        uint256 mine = checkInsOf[msg.sender] + 1;
        checkInsOf[msg.sender] = mine;
        emit CheckedIn(msg.sender, mine, totalCheckIns);
    }

    /// @notice Read-only preview of whether `user` can check in now.
    /// @return ok True if `checkIn` would succeed for `user`.
    /// @return retryAt Earliest timestamp the user may check in again
    ///         (0 when the blocker is not the cooldown).
    function canCheckIn(address user) external view returns (bool ok, uint256 retryAt) {
        if (paused) return (false, 0);
        uint256 last = lastCheckInAt[user];
        if (last != 0 && block.timestamp < last + COOLDOWN) {
            return (false, last + COOLDOWN);
        }
        if (checkInsOnDay[block.timestamp / 1 days] >= MAX_CHECKINS_PER_DAY) {
            return (false, 0);
        }
        return (true, 0);
    }

    /// @notice Pause or resume check-ins. Owner only.
    function setPaused(bool paused_) external {
        if (msg.sender != owner) revert NotOwner();
        paused = paused_;
        emit Paused(paused_);
    }
}
