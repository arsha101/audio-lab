from audiolab.console import disable_quick_edit

disable_quick_edit()  # first, before the slow imports: a click must not freeze the app

from audiolab.ui.app import main  # noqa: E402

raise SystemExit(main())
