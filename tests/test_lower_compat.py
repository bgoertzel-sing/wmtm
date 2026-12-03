"""t-2026-12-04-wmtm-manhin-ea005032: wmtm.master_loader.upstream_lower picks tmpl.lower_pettachainer when the
semantic-parsing-hitl checkout has it (377c05f6, in ea005032) and tmpl.lower otherwise (24e37182, 660127d9, 32722e26).
Synthetic layouts run everywhere (each in its own interpreter, so no cached tmpl package leaks between cases); real
checkouts run when present (WMTM_TEST_SPH_OLD / WMTM_TEST_SPH_NEW = <checkout>/templates)."""
import os, subprocess, sys, textwrap
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = os.environ.get("WMTM_TEST_SPH_OLD") or os.path.expanduser("~/scratch/pma/sph-24e37182/templates")
NEW = os.environ.get("WMTM_TEST_SPH_NEW") or os.path.expanduser(
    "~/research-agent/projects/omegaclaw/mh5/upstream/regen/templates")


def _layout(tmp_path, files):
    t = tmp_path / "templates"
    (t / "tmpl").mkdir(parents=True)
    (t / "tmpl" / "__init__.py").write_text("")
    for name, body in files.items():
        (t / "tmpl" / name).write_text(textwrap.dedent(body))
    return str(t)


def _which(tdir, extra=""):
    code = ("import sys; sys.path.insert(0, %r)\n"
            "from wmtm import master_loader as ML\n"
            "L, B, CAT = ML._tmpl(%r)\n"
            "print(L.__name__, getattr(L, 'WHO', '-'))\n%s") % (REPO, tdir, extra)
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60, cwd=REPO)


_BC = {"blocks.py": "", "catalog.py": ""}


def test_old_layout_uses_tmpl_lower(tmp_path):
    t = _layout(tmp_path, {**_BC, "lower.py": "WHO = 'old'\nMASTER = 'pettachainer-master'\n"})
    r = _which(t)
    assert r.returncode == 0, r.stderr
    assert r.stdout.split() == ["tmpl.lower", "old"]


def test_new_layout_uses_lower_pettachainer(tmp_path):
    t = _layout(tmp_path, {**_BC, "lower.py": "WHO = 'helpers'\n",
                           "lower_pettachainer.py": "from .lower import WHO as _H\nWHO = 'new'\n"})
    r = _which(t)
    assert r.returncode == 0, r.stderr
    assert r.stdout.split() == ["tmpl.lower_pettachainer", "new"]


def test_error_inside_lower_pettachainer_is_not_hidden(tmp_path):
    """Control: a broken new module must raise, not fall back silently to the helpers-only tmpl.lower."""
    t = _layout(tmp_path, {**_BC, "lower.py": "WHO = 'helpers'\n",
                           "lower_pettachainer.py": "import no_such_module_xyz\nWHO = 'new'\n"})
    r = _which(t)
    assert r.returncode != 0 and "no_such_module_xyz" in r.stderr


def test_pc_shadow_master_load_uses_the_same_pick(tmp_path):
    t = _layout(tmp_path, {**_BC, "lower.py": "WHO = 'helpers'\n",
                           "lower_pettachainer.py": "WHO = 'new'\nMASTER = 'm'\ndef predicates(target):\n    return ['P_new']\n"})
    os.makedirs(os.path.join(t, "generated"))
    open(os.path.join(t, "generated", "seeded_rules.pettachainer-master.metta"), "w").write("(: r1 x)\n")
    code = ("import sys; sys.path.insert(0, %r)\nfrom wmtm import pc_shadow as P\n"
            "m = P._master_load({'shadow_load_order': 'master', 'shadow_sph_templates': %r}, ['(Member a c1)'])\n"
            "print(m['positive_only'])") % (REPO, t)
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60, cwd=REPO)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "['P_new', 'c1']"


@pytest.mark.skipif(not os.path.isfile(os.path.join(OLD, "tmpl", "lower.py")), reason="no 24e37182 templates")
def test_real_old_pin_is_the_unchanged_tmpl_lower():
    """Under the old pin the picked module IS tmpl.lower (same object), so every lowering is byte-identical."""
    r = _which(OLD, "import tmpl.lower as X; print(L is X, len(L.predicates(L.MASTER)) > 0)\n")
    assert r.returncode == 0, r.stderr
    assert r.stdout.split() == ["tmpl.lower", "-", "True", "True"]


@pytest.mark.skipif(not os.path.isfile(os.path.join(NEW, "tmpl", "lower_pettachainer.py")), reason="no ea005032 templates")
def test_real_new_pin_uses_lower_pettachainer():
    r = _which(NEW, "print(hasattr(L, 'lower'), hasattr(L, 'question'), len(L.predicates(L.MASTER)) > 0)\n")
    assert r.returncode == 0, r.stderr
    assert r.stdout.split() == ["tmpl.lower_pettachainer", "-", "True", "True", "True"]


SCRIPT = os.path.join(REPO, "scripts", "fetch_semparse_hitl.sh")
SRC = os.environ.get("WMTM_TEST_SEMPARSE_SRC_EA") or os.path.expanduser(
    "~/research-agent/projects/omegaclaw/mh5/upstream/hitl")


@pytest.mark.skipif(not os.path.exists(os.path.join(SRC, ".git")), reason="no local semantic-parsing-hitl clone")
def test_fetch_script_ea005032_from_a_local_clone(tmp_path):
    if subprocess.run(["git", "-C", SRC, "cat-file", "-e", "ea005032ebb6b2ae9c4ac78109f188c4c41be47e^{commit}"]).returncode:
        pytest.skip("clone lacks ea005032")
    d = tmp_path / "sph"
    r = subprocess.run(["bash", SCRIPT, str(d), "ea005032"], env=dict(os.environ, SEMPARSE_SRC=SRC),
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    v = (d / "VERSION").read_text()
    assert "commit=ea005032ebb6b2ae9c4ac78109f188c4c41be47e\n" in v
    assert "seeded_rules.pettachainer-master.metta=380227aa" in v and "modes/improvise.txt=3b50d13c" in v
    from wmtm import semparse_catalog as SC
    assert SC.verify_checkout(str(d)) == str(d)
