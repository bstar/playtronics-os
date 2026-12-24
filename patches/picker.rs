        // PLAYTRONICS local portal. Never infer consent from navigation.
        if let Some(out) = std::env::var_os("PT_PICKER_OUTPUT") {
            if k.code == KeyCode::Esc {
                self.quit = true;
                return;
            }
            if k.code == KeyCode::Enter && k.modifiers.contains(starcore::crossterm::event::KeyModifiers::CONTROL) {
                let mut paths = Vec::new();
                if let Some(name) = std::env::var_os("PT_SAVE_NAME") {
                    let path = self.view.active_dir.join(name);
                    if path.exists() { return; }
                    paths.push(path);
                } else if std::env::var_os("PT_PICK_DIRECTORY").is_some() {
                    paths.push(self.view.active_dir.clone());
                } else {
                    if std::env::var_os("PT_PICK_MULTIPLE").is_some() {
                        paths.extend(self.core.state().selection.paths().map(std::path::Path::to_path_buf));
                    }
                    if paths.is_empty() {
                        paths.extend(self.view.cursor_path.clone());
                    }
                    if paths.iter().any(|p| !p.is_file()) { return; }
                }
                let mut result = String::new();
                for path in paths {
                    let Some(text) = path.to_str() else { return };
                    if !path.is_absolute() || text.contains(['\n','\r']) { return; }
                    result.push_str(text);
                    result.push('\n');
                }
                if !result.is_empty() && std::fs::write(out, result).is_ok() {
                    self.quit = true;
                }
                return;
            }
        }
