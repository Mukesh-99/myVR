"""
Walk The Plank Demo
Version: 1.32.47
"""

#import steve
import viz
import vizact
import vizconnect
import vizmat
import vizfx
import vizfx.postprocess
import vizfx.postprocess.blur
import vizfx.postprocess.color

import screen_flash

import vizinfo
startText = "Use the '1' key to toggle the platform and the '2' key to toggle the pit. 'i' to zoom in on the virtual camera screen, and 'o' to zoom out. \n'Scroll Lock' key will enable or disable the transport "
descriptionInfoPanel = vizinfo.InfoPanel(startText, align=viz.ALIGN_LEFT_TOP, icon=True, key=None)


class Pit(object):
	"""Class for loading the pit object, raising and lowering it, handling sounds, etc.."""

	def __init__(self, useDefaultRepresentation=True):
		self._pit_lowered = False
		self._platform_raised = False

		self._pit_positions = [[0, -8.1, 0], [0, 0, 0]]
		self._platform_positions = [[0, 7, 0], [0, 0, 0]]

		self._camera_target = vizconnect.getDisplay().getNode3d()

		# Load the model and get handles of platform, pit and screen.
		self._model = viz.add('art/pit.osgb')
		self._model.hint(viz.OPTIMIZE_INTERSECT_HINT)
		self._model.setPosition(0, 0, -2.2275)
		self._platform = self._model.getChild('platform')# Get handle to platform object
		self._pit = self._model.getChild('pit')# Get handle to pit object
		self._screen = self._model.getChild('screen')# Get handle to screen object

		self._camera = self._initCameraAndScreen()

		# Create sounds for the platform, etc
		self._platform_running_sound, self._platform_stop_sound = self._initPlatformSounds()
		self._pit_running_sound, self._pit_stop_sound = self._initPitSounds()

		self._initAvatar()
#		if useDefaultRepresentation:
#			self._default_representation = self._initDefaultRepresentation()

		vizact.onupdate(vizconnect.PRIORITY_ANIMATOR+1, self._updateCamera)

#	def _initDefaultRepresentation(self):
#		"""Creates the representation of the user"""
#		avatar = steve.Steve()
#		avatar.disable(viz.INTERSECTION)
#		viz.link(self._camera_target, avatar, srcFlag=viz.ABS_GLOBAL)
#		# Only render avatar for camera
#		avatar.renderOnlyToRenderNodes([self._camera], excludeMainPass=True)
#		return avatar

	def _initAvatar(self):
		# Disable intersections on the avatar so the PitTrackedFaller doesn't detect
		# the avatar.
		vizconnect.getAvatar().getNode3d().disable(viz.INTERSECTION)
		# Hide the avatar
		#vizconnect.getAvatar().getNode3d().visible(False)
		def getHeadDisplay():
			# if avatar
			avatar = vizconnect.getAvatar()
			children = avatar.getAttachmentPoint(vizconnect.AVATAR_HEAD).getChildren()
			displayList = []
			for child in children:
				if child.getClassification() == vizconnect.CLASS_DISPLAY:
					displayList.append(child.getRaw())
			return displayList
#		vizconnect.getAvatar().getNode3d().renderToAllWindowsExcept([vizconnect.getDisplay('main_display').getRaw()], allowRenderNodes=True)

	def _initPlatformSounds(self):
		"""Set up the platform sound file and cache it"""
		platform_running_sound = viz.addAudio('art/audio/platform_running.wav')
		platform_running_sound.play()
		platform_running_sound.pause()
		platform_running_sound.volume(.5)
		platform_stop_sound = viz.addAudio('art/audio/platform_stop.wav')
		platform_stop_sound.play()
		platform_stop_sound.pause()
		return platform_running_sound, platform_stop_sound

	def _initPitSounds(self):
		"""Set up the pit sound file and cache it"""
		pit_running_sound = viz.addAudio('art/audio/pit_running.wav')
		pit_running_sound.play()
		pit_running_sound.pause()
		pit_running_sound.volume(.5)
		pit_stop_sound = viz.addAudio('art/audio/pit_stop.wav')
		pit_stop_sound.play()
		pit_stop_sound.pause()
		return pit_running_sound, pit_stop_sound

	def _initCameraAndScreen(self):
		"""Set up a virtual camera and render its view on the screen"""
		# Create render texture for camera video feed
		video = viz.addRenderTexture()

		# Create render node for camera
		camera = viz.addRenderNode()
		camera.fov = 60.0
		camera.setFov(camera.fov, 1.77, 0.1, 1000)
		camera.setSize(1280, 720)
		camera.setInheritView(False)
		camera.setPosition([-10.94835, 11.09378, 13.61334])
		camera.setRenderTexture(video)
		camera.setMultiSample(viz.AUTO_COMPUTE)
		camera.setRenderLimit(viz.RENDER_LIMIT_FRAME)

		# Get handle to screen object and apply video feed to it
		self._screen.texture(video)
		camera.renderOnlyIfNodeVisible([self._screen])

		# Create HUD for camera
		cameraHud = viz.addRenderNode()
		cameraHud.setParent(camera)
		cameraHud.setHUD(0, 1280, 0, 720)
		cameraHud.setOrder(viz.MAIN_RENDER)
		cameraHud.appearance(viz.TEXREPLACE)

		# Display recording text in camera HUD
		text = viz.addText('RECORDING', parent=cameraHud, fontSize=50, color=viz.RED, pos=(15, 15, 0))
		vizact.ontimer(1.0, text.visible, viz.TOGGLE)
		return camera

	def adjustCameraZoom(self, inc):
		"""Use up/down keys to zoom camera in/out"""
		self._camera.fov = viz.clamp(self._camera.fov - inc*0.5, 5.0, 80.0)
		self._camera.setFov(self._camera.fov, 1.77, 0.1, 1000)

	def getModel(self):
		"""Returns the model for the pit/platform"""
		return self._model

	def reset(self, immediate=True, clearTransport=True):
		"""Resets the pit/platform"""
		for faller in fallerList:
			faller.reset()
			#if clearTransport:
			#	vp.reset()
			if immediate:
				self._pit.clearActions()
				self._pit.clearActions(pool=1)
				self._pit.setPosition([0, 0, 0])
				self._pit_running_sound.stop()
				self._pit.color(viz.WHITE)
				self._pit_lowered = False

				self._platform.clearActions()
				self._platform.setPosition([0, 0, 0])
				self._platform_running_sound.stop()
				self._platform_raised = False
			else:
				faller.update(instantFall=True)
				if self._pit_lowered:
					self.togglePit()
				if self._platform_raised:
					self.togglePlatform()

	def toggleCenterLocation(self):
		"""Toggles the location of the center point of the pit from the middle
		of the platform to the starting platform
		"""
		if self._model.getPosition()[2] < -1.0:
			self._model.setPosition(0.0, 0.0, 0.0)
		else:
			self._model.setPosition(0.0, 0.0, -2.2275)

	def togglePit(self):
		"""Toggle raising/lowering of pit"""
		self._pit_running_sound.stop()
		self._pit_running_sound.play()
		pos = self._pit_positions[self._pit_lowered]
		self._pit.runAction(vizact.moveTo(pos, speed=2.0))
		self._pit.addAction(vizact.call(self._pit_stop_sound.play))
		self._pit.addAction(vizact.call(self._pit_running_sound.pause))

		# Use pit color to blend between lower/upper lightmaps
		duration = self._pit.getActionInstance().getDuration()
		targetColor = viz.WHITE if self._pit_lowered else viz.BLACK
		self._pit.runAction(vizact.fadeTo(targetColor, time=duration), pool=1)

		self._pit_lowered = not self._pit_lowered

	def togglePlatform(self):
		"""Toggles the platform, raised/lowered"""
		self._platform_running_sound.stop()
		self._platform_running_sound.play()
		pos = self._platform_positions[self._platform_raised]
		self._platform.runAction(vizact.moveTo(pos, speed=2.0))
		self._platform.addAction(vizact.call(self._platform_stop_sound.play))
		self._platform.addAction(vizact.call(self._platform_running_sound.pause))

		self._platform_raised = not self._platform_raised

	def _updateCamera(self):
		"""Have camera always point towards view position"""
		pos = self._camera_target.getPosition(viz.ABS_GLOBAL)
		self._camera.lookAt(pos)


class TrackedFaller(viz.VizNode):
	"""Class for simulating a head tracked user falling"""

	# Threshold to clamp height to ground level
	GROUND_CLAMP_THRESHOLD = 0.1

	# Distance from edge to allow before falling
	FALL_EDGE_BUFFER = 0.4

	# Maximum step height allowed
	STEP_HEIGHT = 0.3

	# Maximum fall velocity
	TERMINAL_VELOCITY = 60.0

	# Gravity acceleration
	GRAVITY = 9.8

	def __init__(self, tracker, transport, clientID=viz.MASTER, base=None):
		# Initialize using group node
		if base is None:
			group = viz.addGroup()
			viz.VizNode.__init__(self, group.id)
		else:
			viz.VizNode.__init__(self, base.id)

		self._tracker = tracker
		self._transport = transport
		self._clientID = clientID

		self.addFlashQuad()

		self._disableTransportVerticalMovement = True
		self._offset = viz.Vector()
		self._velocity = 0.0

		# Update tracker every frame
		self._updater = vizact.onupdate(10, self.update)

	def _onFinishedFalling(self):
		"""Callback for when falling is complete"""
		pass

	def _intersect(self, begin, end):
		"""Call to trigger the intersect function"""
		return viz.intersect(begin, end, ignoreBackFace=True)

	def _clearVelocity(self):
		"""Clears the velocity of the faller"""
		if self._velocity > 0.0:
			self._onFinishedFalling()
			self._velocity = 0.0

	def reset(self):
		"""Reset faller to origin"""
		self.setOffset([0, 0, 0])
		self._velocity = 0.0

	def setOffset(self, offset):
		"""Set offset"""
		oldOffset = vizmat.Vector(self._offset)
		self._offset.set(offset)
		self.setPosition(vizmat.Vector(self.getPosition(viz.ABS_GLOBAL))+self._offset-oldOffset, viz.ABS_GLOBAL)

	def getVelocity(self):
		"""Returns the veloicty of the faller"""
		return self._velocity

	def update(self, instantFall=False):
		"""Updates the position, velocity, etc of the faller"""
		# Get tracker position
#		if self._disableTransportVerticalMovement:
#			transport_pos = self._transport.getPosition()
#			transport_pos[1] = 0
#			self._transport.setPosition(transport_pos)

		tracker_pos = self._tracker.getPosition(viz.ABS_GLOBAL)
		tracker_pos[1] = self._transport.getPosition(viz.ABS_GLOBAL)[1]
		selfPos = self.getPosition(viz.ABS_GLOBAL)

		# Get current view position
		view_pos = vizmat.Vector(tracker_pos)
		view_pos[1] += self.STEP_HEIGHT

		# Perform intersection to determine height of view above ground
		line_end = view_pos - [0, 500, 0]
		isections = [self._intersect(view_pos, line_end)]

		# Check points around position to allow buffer around edges
		if self.FALL_EDGE_BUFFER > 0.0:
			buf = self.FALL_EDGE_BUFFER
			isections.append(self._intersect(view_pos+[buf, 0, 0], line_end+[buf, 0, 0]))
			isections.append(self._intersect(view_pos+[-buf, 0, 0], line_end+[-buf, 0, 0]))
			isections.append(self._intersect(view_pos+[0, 0, buf], line_end+[0, 0, buf]))
			isections.append(self._intersect(view_pos+[0, 0, -buf], line_end+[0, 0, -buf]))

		# Get intersection with largest height
		try:
			info = max((info for info in isections if info.valid), key=lambda info: info.point[1])
		except ValueError:
			info = isections[0]

		# if the center intersection is only slightly lower (step height), favor that
		if isections[0].point[1]+self.STEP_HEIGHT > info.point[1]:
			info = isections[0]

		if info.valid:
			if instantFall:
				self._offset[1] = info.point[1]
				self._clearVelocity()
			else:
				# Get height above ground
				ground_height = info.point[1]

				# If current offset is greater than ground height, then apply gravity
				if self._offset[1] > ground_height:
					dt = viz.getFrameElapsed()
					self._velocity = min(self._velocity + (self.GRAVITY * dt), self.TERMINAL_VELOCITY)
					self._offset[1] -= (self._velocity * dt)

				# Clamp to ground level if fallen below threshold
				if self._offset[1] - self.GROUND_CLAMP_THRESHOLD < ground_height:
					self._offset[1] = ground_height
					self._clearVelocity()

		# Update position/orientation
		self.setPosition(selfPos[0], self._offset[1], selfPos[2], viz.ABS_GLOBAL)


class PitTrackedFaller(TrackedFaller):
	"""Derived tracked faller class for performing action when finished falling"""
	def _onFinishedFalling(self):
		if self.getVelocity() > 6.0:
			self.fallAction()

	def onHide(self):
		self._flashQuad.visible(False)
		self._blurEffect.setEnabled(False)

	def addFlashQuad(self):
		self._flashQuad = screen_flash.Flasher(clientMask=self._clientID,
												color=viz.RED)
#		# Add blur effect for fall action
#		self._blurEffect = vizfx.postprocess.blur.DirectionalBlurEffect(samples=3, angle=90)
#		vizfx.postprocess.addEffect(self._blurEffect)

	def fallAction(self):
		"""Flashes screen red and animates blur effect"""
		fallSound.stop()
		fallSound.play()
		print((self._clientID))
		self._flashQuad.flash()
#		self._flashQuad.runAction(vizact.sequence(fade_out, vizact.method.visible(False)))
#		self._flashQuad.runAction(vizact.call(self._blurEffect.setDistance, vizact.mix(50, 0, time=2.5)), pool=1)

#vizconnect_path = '../vizconnect_configs/vizconnect_config.py'
import vizinput
import sys
sys.path.append('../Demos')
from configuration import *

vizconnect_dict = VIZCONNECT_DICT
vizconnect_configs = VIZCONNECT_CONFIGS

configuration = vizinput.choose('Select a Vizconnect configuration', vizconnect_configs)

vizconnect_path = '../vizconnect_configs/{}'.format(vizconnect_dict[vizconnect_configs[configuration]])


## Add the local events (events specific to this demo)
#vizconnect.go('../vizconnect_configs/vizconnect_config_local_events_plank.py')

# Load the vizconnect configuration.
if __name__ == '__main__':
	vizconnect.go(vizconnect_path)
	vizfx.addDirectionalLight(euler=(0, 90, 0))
else:
	vizconnect.go('./multiscript_vizconnect_config.py')

# Add a viewpoint to reset the user so they start at one end of the platform, provided
# they are standing at their tracker origin.
#vp = vizconnect.addViewpoint(pos=[0, 0, 0], posMode=vizconnect.VIEWPOINT_MATCH_BASE)

#Set Desktop Resolution
#viz.window.setSize([1280,720])

# create a pit
myPit = Pit()


def setTransportEnabled(state):
	"""Sets whether the default vizconnect transport is enabled"""
	if vizconnect.getTransport():
		vizconnect.getTransport().getRaw().updateEvent.setEnabled(state)


# add a special callback so that the center location can be toggled
vizact.onkeydown(viz.KEY_F12, myPit.toggleCenterLocation)

vizact.addCallback(viz.getEventID('TOGGLE_PIT'), lambda e: myPit.togglePit())
vizact.addCallback(viz.getEventID('TOGGLE_PLATFORM'), lambda e: myPit.togglePlatform())
vizact.addCallback(viz.getEventID('CAMERA_ZOOM_IN'), lambda e: myPit.adjustCameraZoom(e.mag))
vizact.addCallback(viz.getEventID('CAMERA_ZOOM_OUT'), lambda e: myPit.adjustCameraZoom(-e.mag))
vizact.addCallback(viz.getEventID('ENABLE/DISABLE_TRANSPORT'), lambda e: setTransportEnabled(viz.TOGGLE))

# Add fall sound
RINGING_SOUND_ENABLED = False
if RINGING_SOUND_ENABLED:
	fallSound = viz.addAudio('art/audio/pit_fall.wav')
else:
	fallSound = viz.addAudio('art/audio/pit_thud.wav')


# Create tracked faller and link to main view
fallerList = []
for avatar in list(vizconnect.getAvatarDict().values()):
	clientID = viz.MASTER
	if hasattr(avatar, 'CLIENT_ID'):
		clientID = avatar.CLIENT_ID
	fallerList.append(PitTrackedFaller(tracker=avatar.getNode3d(),
										transport=avatar.getParent().getNode3d(),
										base=vizconnect.getMovableNode(avatar).getNode3d(),
										clientID=clientID))


def hide():
	"""Function used to remove/hide/disable non vizard resources. This is
	necessary to supply context switching between multiple, demos or scripts.
	"""
	myPit.reset(immediate=True)
	vizconnect.resetVirtualTransformation()
	setTransportEnabled(True)
#	vp.remove(vizconnect.getDisplay())


def show():
	"""Used by multiscripting, shows or restores any necessary settings"""
#	for avatar in vizconnect.getAvatarDict().values():
#		vp.add(avatar)
#		vp.reset()
#	vp.add(vizconnect.getAvatar())
#	vp.reset()
	setTransportEnabled(False)
	vizconnect.getAvatar().getNode3d().disable(viz.INTERSECTION)


if __name__ == "__main__":
	show()
