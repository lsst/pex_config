# This file is part of pex_config.
#
# Developed for the LSST Data Management System.
# This product includes software developed by the LSST Project
# (http://www.lsst.org).
# See the COPYRIGHT file at the top-level directory of this distribution
# for details of code ownership.
#
# This software is dual licensed under the GNU General Public License and also
# under a 3-clause BSD license. Recipients may choose which of these licenses
# to use; please see the files gpl-3.0.txt and/or bsd_license.txt,
# respectively.  If you choose the GPL option then the following text applies
# (but note that there is still no warranty even if you opt for BSD instead):
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.

import inspect
import pickle
import unittest

import lsst.pex.config as pexConfig
import lsst.pex.config.history as pexConfigHistory
from lsst.pex.config.callStack import StackFrame


class PexTestConfig(pexConfig.Config):
    """Simple test config."""

    a = pexConfig.Field("Parameter A", float, default=1.0)


class StackFrameTest(unittest.TestCase):
    """Test the line numbers of stack frames."""

    def testLineNumbers(self):
        """The line number that is looked up on demand is that of the time at
        which the instance was made, also after pickling.
        """
        expected = []
        frames = []

        def record():
            frame = inspect.currentframe().f_back
            expected.append(frame.f_lineno)
            frames.append(StackFrame.fromFrame(frame))

        source = """
def function(n):
    for _ in range(n):
        record()

    exec("\\n\\nrecord()")
record()
function(
    2
); record()
"""
        exec(compile(source, "recorded.py", "exec"), {"record": record})
        self.assertEqual(expected, [7, 4, 4, 3, 10])
        self.assertIsNotNone(frames[0]._code)
        copies = pickle.loads(pickle.dumps(frames))
        self.assertEqual([frame.lineno for frame in frames], expected)
        self.assertEqual([frame.lineno for frame in copies], expected)
        self.assertIsNone(frames[0]._code)


class HistoryTest(unittest.TestCase):
    """Test history recording."""

    def testHistory(self):
        b = PexTestConfig()
        b.update(a=4.0)
        pexConfigHistory.Color.colorize(False)
        output = b.formatHistory("a", writeSourceLine=False)

        # The history differs depending on how the tests are executed and might
        # depend on pytest internals. We therefore test the output for the
        # presence of strings that we know should be there.

        # For reference, this is the output from running with unittest.main()
        """a
1.0 unittest.main()
    self.runTests()
    self.result = testRunner.run(self.test)
    test(result)
    return self.run(*args, **kwds)
    test(result)
    return self.run(*args, **kwds)
    testMethod()
    b = PexTestConfig()
    a = pexConfig.Field('Parameter A', float, default=1.0)
4.0 unittest.main()
    self.runTests()
    self.result = testRunner.run(self.test)
    test(result)
    return self.run(*args, **kwds)
    test(result)
    return self.run(*args, **kwds)
    testMethod()
    b.update(a=4.0)"""

        self.assertTrue(output.startswith("a\n1.0"))
        print(output)
        self.assertIn(
            """
    b = PexTestConfig()
    a = pexConfig.Field("Parameter A", float, default=1.0)
4.0""",
            output,
        )

        self.assertIn("\n    b.update(a=4.0)", output)

    def testContainers(self):
        """Test that the history of a field with a container can be printed."""

        class ContainerConfig(pexConfig.Config):
            numbers = pexConfig.ListField[int]("Numbers.", default=[1])
            names = pexConfig.DictField[str, int]("Names.", default={"a": 1})

        config = ContainerConfig()
        config.numbers = [1, 2]
        config.names = {"b": 2}
        self.assertRegex(config.formatHistory("numbers"), r"(?s)^numbers\n\[1\] .*\n\[1, 2\] ")
        self.assertRegex(config.formatHistory("names"), r"(?s)^names\n\{'a': 1\} .*\n\{'b': 2\} ")


if __name__ == "__main__":
    unittest.main()
