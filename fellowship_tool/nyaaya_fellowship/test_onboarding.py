"""Number normalisation is the one piece of onboarding logic with a real branch:
the whole OTP login hangs on the stored mobile matching 91XXXXXXXXXX exactly."""

from fellowship_tool.nyaaya_fellowship.onboarding import _normalise_mobile


def test_normalise_mobile():
	assert _normalise_mobile("8015320210") == "918015320210"
	assert _normalise_mobile("918015320210") == "918015320210"
	assert _normalise_mobile("+91 80153 20210") == "918015320210"
	assert _normalise_mobile("") == ""
	assert _normalise_mobile(None) is None


if __name__ == "__main__":
	test_normalise_mobile()
	print("ok")
