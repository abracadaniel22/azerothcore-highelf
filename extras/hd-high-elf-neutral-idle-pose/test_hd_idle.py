# SPDX-License-Identifier: GPL-2.0-only
"""Source-only checks plus opt-in local-asset installation/recovery checks."""
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile
import unittest
import math

import hd_idle
from hd_idle import client_view, digest
from neutral_lib.dbc import Dbc
from neutral_lib.m2 import Model
from neutral_lib.preservation import verify_preservation
from neutral_lib.mpq import MPQArchive, write_archive
from neutral_lib import install as file_install
from neutral_lib.hd_appearance.appearance import blue_faces
from hd_models import globals_for
from neutral_lib.portrait import rotate
from rig_space import unit, sub, dot, descendant, arm_chain


@unittest.skipUnless(os.environ.get('HIGH_ELF_HD_FEMALE_ARM_MODEL') and os.environ.get('HIGH_ELF_HD_FEMALE_ARM_BASELINE'),
                     'Requires authorized relaxed-arm and accepted shoulder models')
class LocalFemaleArmChecks(unittest.TestCase):
    def test_arm_hang_preserves_shoulders_lengths_bend_and_all_other_model_bytes(self):
        from hd_models import pose_frames,frame_point
        from neutral_lib.m2 import inverse
        before=Model(Path(os.environ['HIGH_ELF_HD_FEMALE_ARM_BASELINE']).read_bytes())
        after=Model(Path(os.environ['HIGH_ELF_HD_FEMALE_ARM_MODEL']).read_bytes())
        verify_preservation(before.data,after.data)
        roots=[before.keys.index(k) for k in (0,1)]
        allowed={i for bone in roots for i in range(before.bones+bone*88+48,before.bones+bone*88+56)}
        self.assertEqual([i for i,(a,b) in enumerate(zip(before.data,after.data)) if a!=b and i not in allowed],[])
        self.assertGreater(len(after.data),len(before.data))
        chest=before.parents[before.keys.index(2)]
        chains=[arm_chain(before,k,i) for k,i in ((0,13),(1,8))]
        needed={chest}|{b for chain in chains for b in chain}
        def length(v):return math.sqrt(dot(v,v))
        def bend(a,b):return math.degrees(math.acos(max(-1.,min(1.,dot(unit(a),unit(b))))))
        for variant,seq in after.standing.items():
            for time in list(range(0,after.duration(seq),16))+[after.duration(seq)]:
                old=pose_frames(before,seq,time,needed);new=pose_frames(after,seq,time,needed)
                for side,(a,e,w) in enumerate(chains):
                    op={b:frame_point(old[b],before.pivots[b]) for b in (a,e,w)}
                    np={b:frame_point(new[b],after.pivots[b]) for b in (a,e,w)}
                    self.assertLess(length(sub(op[a],np[a])),.00001)
                    ou,ol=sub(op[e],op[a]),sub(op[w],op[e])
                    nu,nl=sub(np[e],np[a]),sub(np[w],np[e])
                    self.assertLess(abs(length(ou)-length(nu)),.00001)
                    self.assertLess(abs(length(ol)-length(nl)),.00001)
                    self.assertLess(abs(bend(ou,ol)-bend(nu,nl)),.01)
                    for first,second in ((ou,nu),(ol,nl)):
                        v=rotate(inverse(old[chest][0]),first);r=rotate(inverse(new[chest][0]),second)
                        sign=1 if side==0 else -1
                        old_angle=math.degrees(math.atan2(sign*v[1],-v[2]));new_angle=math.degrees(math.atan2(sign*r[1],-r[2]))
                        reduction=(old_angle-new_angle+180)%360-180
                        self.assertAlmostEqual(reduction,6.,delta=.05)


@unittest.skipUnless(all(os.environ.get('HIGH_ELF_HD_FEMALE_SHOULDER_'+key)
                        for key in ('MODEL','BASELINE','NATIVE','DONOR')),
                     'Requires authorized female shoulder model, baseline and original HD pair')
class LocalFemaleShoulderChecks(unittest.TestCase):
    def test_forward_shoulders_preserve_lengths_other_bones_portraits_and_glow(self):
        from hd_models import pose_frames,frame_point,globals_for
        from neutral_lib.m2 import multiply,inverse
        models={key:Model(Path(os.environ['HIGH_ELF_HD_FEMALE_SHOULDER_'+key]).read_bytes())
                for key in ('MODEL','BASELINE','NATIVE','DONOR')}
        after,before,native,donor=(models[k] for k in ('MODEL','BASELINE','NATIVE','DONOR'))
        verify_preservation(before.data,after.data)
        self.assertEqual(len(before.data),len(after.data))
        roots={native.keys.index(k) for k in (2,3)}
        arms={b for b in range(native.bone_count) if any(descendant(native,b,r) for r in roots)}
        def payload(model,header,block,seq,size):
            n,at=struct.unpack_from('<II',model.data,header+block)
            if seq>=n:return (0,b'')
            count,offset=struct.unpack_from('<II',model.data,at+seq*8)
            return count,model.data[offset:offset+count*size]
        for bone in range(native.bone_count):
            if bone in arms:continue
            for field,size in ((16,12),(36,8),(56,12)):
                h=before.bones+bone*88+field
                for seq in before.standing.values():
                    for block,stride in ((4,4),(12,size)):
                        self.assertEqual(payload(before,h,block,seq,stride),payload(after,h,block,seq,stride))
        # The complete camera records, glow records and their standing samples stay exact.
        n,camera=struct.unpack_from('<II',before.data,272)
        self.assertEqual(before.data[camera:camera+n*100],after.data[camera:camera+n*100])
        n,weights=struct.unpack_from('<II',before.data,88)
        self.assertEqual(before.data[weights:weights+n*20],after.data[weights:weights+n*20])
        for i in range(n):
            for seq in before.standing.values():
                for block,size in ((4,4),(12,2)):
                    self.assertEqual(payload(before,weights+i*20,block,seq,size),payload(after,weights+i*20,block,seq,size))
        chains=[]
        for arm,shoulder,finger,pinky in ((0,2,13,15),(1,3,8,10)):
            a,e,w=arm_chain(native,arm,finger);da,de,dw=arm_chain(donor,arm,finger)
            chains.append((native.keys.index(shoulder),a,e,w,donor.keys.index(shoulder),da,de,dw,finger,pinky))
        head=native.keys.index(6)
        needed={head,native.parents[head],6,8,19,20}
        needed.update(b for chain in chains for b in chain[:4])
        needed.update(after.parents[c[0]] for c in chains)
        donor_bones={b for c in chains for b in c[4:8]}
        def distance(a,b):return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))
        def angle(a,b):return math.degrees(math.acos(max(-1.,min(1.,dot(unit(a),unit(b))))))
        for variant,seq in after.standing.items():
            for time in list(range(0,after.duration(seq),33))+[after.duration(seq)]:
                old_frames=pose_frames(before,seq,time,needed)
                frames=pose_frames(after,seq,time,needed)
                source=globals_for(donor,donor.standing[variant],time,donor_bones)
                for key in (head,native.parents[head],6,8,19,20):
                    self.assertLess(distance(frame_point(old_frames[key],before.pivots[key]),frame_point(frames[key],after.pivots[key])),.0001)
                for side,(s,a,e,w,ds,da,de,dw,finger,pinky) in enumerate(chains):
                    old={b:frame_point(old_frames[b],before.pivots[b]) for b in (s,a,e,w)}
                    new={b:frame_point(frames[b],after.pivots[b]) for b in (s,a,e,w)}
                    for first,last in ((s,a),(a,e),(e,w)):
                        self.assertLess(abs(distance(old[first],old[last])-distance(new[first],new[last])),.0001)
                    self.assertGreater(new[a][0]-old[a][0],.01)
                    self.assertLess(new[a][0]-old[a][0],.06)
                    self.assertGreater(abs(sum(x*y for x,y in zip(old_frames[w][0],frames[w][0]))),.99999)
                    # Remove the intentional chest-relative shoulder sweep before
                    # comparing the two calibrated anatomical planes.
                    parent=after.parents[s];axis=rotate(frames[parent][0],(0.,0.,1.))
                    theta=math.radians(18)*(-1 if side==0 else 1)
                    swing=tuple(x*math.sin(theta/2) for x in axis)+(math.cos(theta/2),)
                    shoulder=multiply(inverse(swing),frames[s][0])
                    for q,dq,p,r,sp,sr in ((shoulder,source[ds],s,a,ds,da),
                                             (frames[a][0],source[da],a,e,da,de),
                                             (frames[e][0],source[de],e,w,de,dw)):
                        self.assertLess(angle(rotate(q,sub(native.pivots[r],native.pivots[p])),
                                              rotate(dq,sub(donor.pivots[sr],donor.pivots[sp]))),.05)
                    palm=sub(native.pivots[native.keys.index(finger)],native.pivots[native.keys.index(pinky)])
                    source_palm=sub(donor.pivots[donor.keys.index(finger)],donor.pivots[donor.keys.index(pinky)])
                    for q,dq,primary,secondary,reference in (
                            (shoulder,source[ds],sub(donor.pivots[da],donor.pivots[ds]),sub(native.pivots[e],native.pivots[a]),sub(donor.pivots[de],donor.pivots[da])),
                            (frames[a][0],source[da],sub(donor.pivots[de],donor.pivots[da]),sub(native.pivots[w],native.pivots[e]),sub(donor.pivots[dw],donor.pivots[de])),
                            (frames[e][0],source[de],sub(donor.pivots[dw],donor.pivots[de]),palm,source_palm)):
                        axis=unit(rotate(dq,primary));actual=rotate(q,secondary);wanted=rotate(dq,reference)
                        actual=sub(actual,tuple(dot(actual,axis)*v for v in axis))
                        wanted=sub(wanted,tuple(dot(wanted,axis)*v for v in axis))
                        self.assertLess(angle(actual,wanted),.05)


@unittest.skipUnless(os.environ.get('HIGH_ELF_HD_FEMALE_MODEL') and os.environ.get('HIGH_ELF_HD_FEMALE_BASELINE'),
                     'Requires authorized generated and baseline female models')
class LocalFemaleHairMotionChecks(unittest.TestCase):
    def test_hair_preserves_native_gesture_motion_and_portrait(self):
        from hd_models import pose_frames, frame_point
        candidate=Model(Path(os.environ['HIGH_ELF_HD_FEMALE_MODEL']).read_bytes())
        baseline=Model(Path(os.environ['HIGH_ELF_HD_FEMALE_BASELINE']).read_bytes())
        bones={56,69,73,74,77,129,130,133,134,135,137,158,159,161,162,163,164,168,170,171,172,173,177,178,180,181}
        maxima=[]
        for model in (baseline,candidate):
            angle_max=distance_max=endpoint_max=0.
            for seq in model.standing.values():
                previous=first=None
                for time in list(range(0,model.duration(seq),33))+[model.duration(seq)]:
                    frames=pose_frames(model,seq,time,bones)
                    if first is None:first=frames
                    if previous:
                        for b in bones:
                            angle=math.degrees(2*math.acos(min(1,abs(sum(x*y for x,y in zip(frames[b][0],previous[b][0]))))))
                            distance=math.sqrt(sum((x-y)**2 for x,y in zip(frame_point(frames[b],model.pivots[b]),frame_point(previous[b],model.pivots[b]))))
                            angle_max=max(angle_max,angle);distance_max=max(distance_max,distance)
                    previous=frames
                for b in bones:
                    endpoint_max=max(endpoint_max,max(abs(x-y) for x,y in zip(frame_point(first[b],model.pivots[b]),frame_point(previous[b],model.pivots[b]))))
            maxima.append((angle_max,distance_max,endpoint_max))
        self.assertLessEqual(maxima[1][0],maxima[0][0]+.1)
        self.assertLessEqual(maxima[1][1],maxima[0][1]+.001)
        self.assertLessEqual(maxima[1][2],maxima[0][2]+.0001)
        n,a=struct.unpack_from('<II',baseline.data,272)
        nn,aa=struct.unpack_from('<II',candidate.data,272)
        self.assertEqual((n,baseline.data[a:a+n*100]),(nn,candidate.data[aa:aa+nn*100]))


@unittest.skipUnless(os.environ.get('HIGH_ELF_HD_STANCE_MODEL') and os.environ.get('HIGH_ELF_HD_STANCE_BASELINE'),
                     'Requires authorized generated and baseline stance models')
class LocalFemaleStanceChecks(unittest.TestCase):
    def test_wider_grounded_legs_preserve_segment_lengths(self):
        from hd_models import pose_frames, frame_point
        before=Model(Path(os.environ['HIGH_ELF_HD_STANCE_BASELINE']).read_bytes())
        after=Model(Path(os.environ['HIGH_ELF_HD_STANCE_MODEL']).read_bytes())
        bones={6,8,13,14,19,20,27,28,33,34}
        def distance(a,b):return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))
        for variant,seq in after.standing.items():
            for time in list(range(0,after.duration(seq),33))+[after.duration(seq)]:
                a=pose_frames(before,seq,time,bones);b=pose_frames(after,seq,time,bones)
                points_a={i:frame_point(a[i],before.pivots[i]) for i in bones}
                points_b={i:frame_point(b[i],after.pivots[i]) for i in bones}
                for foot in (19,20,27,28,33,34):
                    self.assertLess(abs(points_a[foot][2]-points_b[foot][2]),.0001)
                    self.assertGreater(abs(sum(x*y for x,y in zip(a[foot][0],b[foot][0]))),.999999)
                for hip,knee,foot in ((6,13,19),(8,14,20)):
                    self.assertLess(abs(distance(points_a[hip],points_a[knee])-distance(points_b[hip],points_b[knee])),.0001)
                    self.assertLess(abs(distance(points_a[knee],points_a[foot])-distance(points_b[knee],points_b[foot])),.0001)
                width=points_b[20][1]-points_b[19][1]
                self.assertGreater(width,.07)
                if variant==0 and time==0:
                    self.assertGreater(width,1.3*(points_a[20][1]-points_a[19][1]))


@unittest.skipUnless(os.environ.get('HIGH_ELF_HD_MALE_MODEL'), 'Requires authorized local generated male model')
class LocalHairMotionChecks(unittest.TestCase):
    def test_front_strands_have_no_frame_or_loop_flips(self):
        from hd_models import pose_frames, frame_point
        model=Model(Path(os.environ['HIGH_ELF_HD_MALE_MODEL']).read_bytes())
        bones={130,131,135,145,158,159,162,165,168,169,171,174,177,179}
        for seq in model.standing.values():
            previous=None
            first=None
            for time in list(range(0,model.duration(seq),33))+[model.duration(seq)]:
                frames=pose_frames(model,seq,time,bones)
                if first is None:first=frames
                if previous:
                    for b in bones:
                        angle=math.degrees(2*math.acos(min(1,abs(sum(x*y for x,y in zip(frames[b][0],previous[b][0]))))))
                        distance=math.sqrt(sum((x-y)**2 for x,y in zip(frame_point(frames[b],model.pivots[b]),frame_point(previous[b],model.pivots[b]))))
                        self.assertLess(angle,10., 'Abrupt hair rotation at bone '+str(b))
                        self.assertLess(distance,.025,'Abrupt hair position at bone '+str(b))
                previous=frames
            for b in bones:
                self.assertLess(max(abs(x-y) for x,y in zip(frame_point(first[b],model.pivots[b]),frame_point(previous[b],model.pivots[b]))),.0001)


class SourceChecks(unittest.TestCase):
    def test_arm_relaxation_noop_and_invalid_angle(self):
        from female_arms import settle_female_arms
        self.assertEqual(settle_female_arms(b'unchanged',0)[0],b'unchanged')
        for angle in (-1,13):
            with self.assertRaises(ValueError):settle_female_arms(b'unsupported',angle)

    def test_unknown_rig_rejected_before_parsing(self):
        from hd_models import transform
        with self.assertRaisesRegex(ValueError, 'fingerprints'):
            transform(b'unsupported model', b'unsupported donor', 'Male')

    def test_right_arm_reference_rejects_unsupported_assets(self):
        from female_arms import correct_female_right_arm
        with self.assertRaisesRegex(ValueError,'fingerprints'):
            correct_female_right_arm(b'current',b'unsupported',b'unsupported',{})

    def test_blue_faces_preserve_other_races_and_existing_rows(self):
        rows = [struct.pack('<10I', i + 1, race, sex, 1, 0, 0, 0, flags, 0, 0)
                for i, (race, sex, flags) in enumerate([(10, 0, 1), (12, 0, 1),
                    (12, 0, 17), (12, 1, 17)])]
        data = struct.pack('<4sIIII', b'WDBC', len(rows), 10, 40, 1) + b''.join(rows) + b'\0'
        result, counts = blue_faces(data)
        before, after = Dbc(data), Dbc(result)
        self.assertEqual(before.rows[0], after.rows[0])
        self.assertEqual(len(before.rows), len(after.rows))
        self.assertEqual(after.u(after.rows[1], 7) & 3, 0)
        self.assertEqual(counts, {0: 1, 1: 1})


@unittest.skipUnless(os.environ.get('HIGH_ELF_HD_CLIENT_DATA') and os.environ.get('HIGH_ELF_HD_SERVER_DBC')
                     and os.environ.get('HIGH_ELF_HD_BUNDLES'), 'Requires authorized local baseline and built bundles')
class LocalBundleChecks(unittest.TestCase):
    def test_models_merge_and_guarded_install_rollback(self):
        client_data = Path(os.environ['HIGH_ELF_HD_CLIENT_DATA'])
        server_dbc = Path(os.environ['HIGH_ELF_HD_SERVER_DBC'])
        for bundle_name in json.loads(os.environ['HIGH_ELF_HD_BUNDLES']):
            with self.subTest(bundle=bundle_name):
                bundle = Path(bundle_name)
                manifest = file_install.load_manifest(bundle)
                original_assets = {}
                with client_view(client_data, manifest['locale']) as source:
                    for name, expected in manifest['dependencies'].items():
                        data = source.find(name)[0]
                        self.assertEqual(digest(data), expected)
                        original_assets[name] = data
                with MPQArchive(str(bundle / manifest['files'][0]['candidate'])) as candidate:
                    races = Dbc(candidate.read_file('DBFilesClient/ChrRaces.dbc'))
                    self.assertEqual(sum(not races.u(r, 1) & 1 for r in races.rows), 11)
                    self.assertEqual(races.u(races.keyed()[10], 4), 15476)
                    self.assertEqual(races.u(races.keyed()[12], 4), 40076)
                    for gender in ('Male', 'Female'):
                        name = 'Character/HighElf/' + gender + '/HighElf' + gender
                        data = candidate.read_file(name + '.m2')
                        report = manifest['models'][gender]
                        self.assertEqual(digest(data), report['output_sha256'])
                        model = Model(data)
                        self.assertEqual(set(model.standing), {0, 1, 2, 3})
                        donor = Model(original_assets['Character/NightElf/' + gender + '/NightElf' + gender + '.m2'])
                        for plan in report['standing']:
                            for time in (0, (plan['duration']//2//33)*33, plan['duration']):
                                actual = globals_for(model, plan['sequence'], time, [a[k] for a in report['arm_rest_calibration'] for k in ('upper','elbow')])
                                desired = globals_for(donor, plan['donor_sequence'], time,
                                    [a[k] for a in report['arm_rest_calibration'] for k in ('donor_upper','donor_elbow')])
                                for arm in report['arm_rest_calibration']:
                                    # The approved right-arm pose intentionally differs
                                    # from the Night Elf donor; the accepted-model
                                    # regression below verifies that side independently.
                                    if arm['arm_key']==1 and report.get('female_right_arm'):
                                        continue
                                    for a,b,sa,sb in [(arm['upper'],arm['elbow'],arm['donor_upper'],arm['donor_elbow']),
                                                      (arm['elbow'],arm['wrist'],arm['donor_elbow'],arm['donor_wrist'])]:
                                        first=unit(rotate(actual[a],sub(model.pivots[b],model.pivots[a])))
                                        second=unit(rotate(desired[sa],sub(donor.pivots[sb],donor.pivots[sa])))
                                        relaxation=report.get('female_arm_settling',{}).get('degrees',0)
                                        if relaxation:
                                            chest=model.parents[model.keys.index(2)]
                                            axis=rotate(actual[chest],(1.,0.,0.))
                                            angle=math.radians(relaxation)*(-1 if arm['arm_key']==0 else 1)
                                            delta=tuple(v*math.sin(angle/2) for v in axis)+(math.cos(angle/2),)
                                            second=rotate(delta,second)
                                        self.assertLess(math.degrees(math.acos(max(-1,min(1,dot(first,second))))),0.05)
                        for bone in report['dedicated_hair_bones']:
                            drape = report.get('long_hair_drape')
                            if drape and bone in drape['bones']:
                                from hd_models import pose_frames, frame_point
                                frame = pose_frames(model,model.standing[0],0,{bone})[bone]
                                actual = frame_point(frame,model.pivots[bone])
                                target = drape['reference_targets'][str(bone)]
                                self.assertLess(max(abs(a-b) for a,b in zip(actual,target)),.0001)
                                continue
                            native_model = Model(original_assets['Character/BloodElf/' + gender + '/BloodElf' + gender + '.m2'])
                            expected = native_model.sample(bone,36,native_model.standing[0],0)
                            actual = model.sample(bone,36,model.standing[0],0)
                            self.assertGreater(abs(sum(a*b for a,b in zip(actual,expected))),0.99999)
                            self.assertLess(max(abs(a-b) for a,b in zip(model.sample(bone,16,model.standing[0],0),
                                native_model.sample(bone,16,native_model.standing[0],0))),.06)
                        if manifest['options']['eye_glow_factor'] == 1:
                            native = original_assets['Character/BloodElf/' + gender + '/BloodElf' + gender + '.m2']
                            corrupt = bytearray(data)
                            seq = next(i for i in range(model.count) if i not in model.standing.values())
                            corrupt[model.animations + seq * 64 + 4] ^= 1
                            with self.assertRaises(ValueError):
                                verify_preservation(native, bytes(corrupt))
                            corrupt = bytearray(data)
                            _, attachments = struct.unpack_from('<II', data, 240)
                            corrupt[attachments + 4] ^= 1
                            with self.assertRaises(ValueError):
                                verify_preservation(native, bytes(corrupt))
                        for variant, seq in sorted(model.standing.items()):
                            expected = model.standing.get(variant + 1, -1)
                            self.assertEqual(struct.unpack_from('<h', data, model.animations + seq * 64 + 60)[0], expected)
                        for i in range(report['unchanged_skins']):
                            old = 'Character/BloodElf/' + gender + '/BloodElf' + gender + '%02d.skin' % i
                            self.assertEqual(candidate.read_file(name + '%02d.skin' % i), original_assets[old])
                with tempfile.TemporaryDirectory(prefix='hd-idle-') as temp:
                    temp = Path(temp)
                    data, server = temp / 'client/Data', temp / 'realm/dbc'
                    (data / manifest['locale']).mkdir(parents=True)
                    server.mkdir(parents=True)
                    # A compact authorized fixture, not another full client copy.
                    write_archive(data / 'patch-A.MPQ', original_assets)
                    baseline = client_data / manifest['files'][0]['target']
                    shutil.copy2(baseline, data / baseline.name)
                    for row in manifest['files']:
                        if row['area'] == 'server':
                            shutil.copy2(server_dbc / row['target'], server / row['target'])
                    args = argparse.Namespace(bundle=bundle, client_data=data, server_dbc=server, receipt=temp / 'receipt')
                    result = hd_idle.install(args)
                    self.assertEqual(result['status'], 'installed-files-sql-pending')
                    self.assertTrue(hd_idle.verify(bundle, data, server)['verified'])
                    with client_view(data, manifest['locale']) as installed:
                        for gender in ('Male', 'Female'):
                            name = 'Character/BloodElf/' + gender + '/BloodElf' + gender + '.m2'
                            self.assertEqual(installed.find(name)[0], original_assets[name])
                    # Later operator edits must block rollback rather than be overwritten.
                    destination = server / 'ChrRaces.dbc'
                    expected = destination.read_bytes()
                    destination.write_bytes(expected + b'operator-change')
                    with self.assertRaises(ValueError):
                        file_install.rollback(args.receipt)
                    destination.write_bytes(expected)
                    file_install.rollback(args.receipt)
                    self.assertEqual(digest((data / baseline.name).read_bytes()), manifest['files'][0]['before'])
                    for row in manifest['files']:
                        if row['area'] == 'server':
                            self.assertEqual(digest((server / row['target']).read_bytes()), row['before'])


@unittest.skipUnless(os.environ.get('HIGH_ELF_HD_RIGHT_ARM_CASE'),
                     'Requires local accepted right-arm fixture paths')
class AcceptedRightArmChecks(unittest.TestCase):
    def test_reproduces_accepted_model_and_preserves_opposite_arm(self):
        from female_arms import correct_female_right_arm
        case=json.loads(Path(os.environ['HIGH_ELF_HD_RIGHT_ARM_CASE']).read_text(encoding='utf8'))
        native=Path(case['native']).read_bytes()
        skins={str(i):Path(path).read_bytes() for i,path in enumerate(case['skins'])}
        baseline=Path(case['baseline']).read_bytes()
        actual,report=correct_female_right_arm(baseline,native,Path(case['donor']).read_bytes(),skins)
        self.assertEqual(actual,Path(case['accepted']).read_bytes())
        self.assertEqual(digest(actual),'07c526ca65d1308421ff7c4ab87ecff678a849c5412e5dcae8d41885bc91019e')
        before=Model(baseline)
        allowed={i for bone in arm_chain(before,1,8)[:2]
                 for i in range(before.bones+bone*88+48,before.bones+bone*88+56)}
        self.assertFalse(any(a!=b and i not in allowed for i,(a,b) in enumerate(zip(baseline,actual))))
        self.assertTrue(report['current_shoulders_and_left_arm_preserved'])
        self.assertLess(report['maximum_limb_length_change'],.0001)
        self.assertEqual(report['standing_variants_checked'],4)


if __name__ == '__main__':
    unittest.main()
