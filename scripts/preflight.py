#!/usr/bin/env python3
"""只发现本机工具/技能入口；不安装、不联网、不调用SDK或设备，也不宣称运行就绪。"""
import argparse
import os
import shutil
from pathlib import Path
from common import output


def inspect(platform, skill_root=None):
    skill_root = Path(skill_root) if skill_root else Path(os.environ.get('CODEX_HOME', str(Path.home()/'.codex'))) / 'skills'
    required = ['python3', 'flutter', 'dart'] + (['adb','emulator','java'] if platform=='android' else ['xcodebuild','xcrun'])
    optional = ['git','gh','node','ffmpeg']
    checks = [{'name': tool, 'required': tool in required, 'path': shutil.which(tool), 'runtime_verified': False} for tool in required+optional]
    candidates = {'flutter-app-development-workflow':['flutter-app-development-workflow-github/SKILL.md','flutter-app-development-workflow/SKILL.md'],
                  'ui-ux-pro-max':['ui-ux-pro-max/SKILL.md'], 'imagegen':['.system/imagegen/SKILL.md'],
                  'design-dna':['design-dna/SKILL.md'], 'impeccable':['impeccable/SKILL.md']}
    skills = [{'name': name, 'entry': next((str(skill_root/p) for p in paths if (skill_root/p).is_file()), None)} for name,paths in candidates.items()]
    return {'platform': platform, 'executables': checks, 'skills': skills,
            'missing_required_executables': [x['name'] for x in checks if x['required'] and not x['path']],
            'not_verified': ['host image generation tool','tool runtime and doctor checks','SDK/license/components','simulator image','designated physical device','signing and package configuration'],
            'ready_to_build': False, 'note': '仅路径发现；AI须继续核对实际能力。iOS需要macOS与Xcode；Pillow只在截图编码需要时使用独立Python环境。'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform',required=True,choices=['android','ios'])
    parser.add_argument('--skill-root');parser.add_argument('--output')
    args=parser.parse_args();output(inspect(args.platform,args.skill_root),args.output)


if __name__=='__main__':main()
