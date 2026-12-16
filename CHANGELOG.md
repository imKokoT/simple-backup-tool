
## 1.0b1 [[commit](https://github.com/imKokoT/simple-backup-tool/commit/7a99bbbb8a5bf8e4a3a1b7e59c4d7d1c04c90508)]

**important changes**:
- **MIT is good but Apache is better (*License change*)**
- fully rewrote project's structure
- now project becomes **beta**!
- **no backward compatibility with *alpha*!**

**current features overview**
- fixes of painful issues of the *alpha*
- close GUI support
- RAM usage optimizations
- powerful pattern search and filtering
- compressed TAR archiver
- encryption with AES or Chacha20Poly1305
- fully streamed backup/restore workflow from pack to final result
- an option to start backup/restore workflow in RAM without affecting drive
- human cli interaction
- human app configuring
- finally scalable API to expand my ideas!

This was hard, I was lazy, but I did it! Of course there is still a lot to do, such as few features of *alpha* was not completed yet. Release is so close, but too far...


## 1.0b2 [[commit](https://github.com/imKokoT/simple-backup-tool/commit/f83050914c446b3c5f0807a07bce2afd43609ae1)]

**important changes**:
- **changed app folder paths**; see [App folders](./docs/App%20folders.md)

**features**
- added `schema.packer.threads` param
- added `manage` operation with several tools to manage the tool:
    - `manage install-launcher` - install launcher script to run the tool from anywhere
    - `manage uninstall-launcher` - uninstall launcher script
    - `manage create-schema` - create a schema from existing template (#41)
    - `manage open-schema` - open an existing schema for editing
    - `manage list-schemas` - show available schemas
    - `manage verify-schema` - verify schema syntax/parameters/values
    - `manage dump-pack` - dump pack\'s metadata (#44)
    - `manage config` - open the app configuration for editing
- added new app config params:
    - `max_logs` - max session logs
    - `experimental` - experimental mode (*currently unused*)
- introduced testing of a few critical parts (still incomplete)
- other stability and user experience improvements 

**issues**:
- fix crash while abort if lock file path is invalid
- fix crash if 2 instances try to access the same logging file
- fix Pack.close() error while verify bad pack
- fix ArchiverStream.seek() does not raise ValueError
- fix wrong path handling in askAnotherPath while restore
- fix crash while parsing malformed `include` schemas's param
- fix documentation grammar/confusing parts etc


## 1.0b3

**features**
- added autoremove session empty logs 
