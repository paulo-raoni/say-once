Mutation: in scope.relpath_of drop the realpath form (loop over normpath only).
Must FAIL: test_s8_macos_links RelpathOf (link_path_with_resolved_root, file_not_exist_yet, relative_cwd_link_form, link_into_project_from_outside), Hooks (read, write new, bash, relative cwd), Enforce strikes/deny, and test_scope.test_realpath_root (flipped).
Must stay GREEN: the 4 path-expectation tests (backstop above, 3 NoBaseline), Shown, link-inside-keeps-name, outside-stays-outside, not-resolved-against-process-folder, reverse root-link tests, no-Python tests.
